from __future__ import annotations

import json
import time
from pathlib import Path
from uuid import uuid4

from bilifighter.config import ColdStartConfig, GLMConfig, GenerationTarget
from bilifighter.domain.models import Candidate, CandidateType, RouteMode
from bilifighter.infra.bilibili_collector import BilibiliCollector
from bilifighter.infra.glm_client import GLMClient
from bilifighter.services.interfaces import CandidateGenerator


class GLMColdStartGenerator(CandidateGenerator):
    def __init__(self, glm_config: GLMConfig, cold_config: ColdStartConfig) -> None:
        self.collector = BilibiliCollector()
        self.client = GLMClient(glm_config)
        self.glm_config = glm_config
        self.cold_config = cold_config
        self.cache_dir = Path(cold_config.cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _cache_file(self, bvid: str) -> Path:
        return self.cache_dir / f"{bvid}.json"

    def _load_cached_payload(self, bvid: str) -> dict | None:
        if not self.cold_config.cache_enabled:
            return None
        path = self._cache_file(bvid)
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            created_at = float(data.get("created_at", 0))
            if time.time() - created_at > self.cold_config.cache_ttl_sec:
                return None
            return data.get("payload")
        except Exception:
            return None

    def _save_cached_payload(self, bvid: str, payload: dict) -> None:
        if not self.cold_config.cache_enabled:
            return
        path = self._cache_file(bvid)
        data = {"created_at": time.time(), "payload": payload}
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def _analyze_visual(self, title: str, desc: str, frame_image_urls: list[str], duration_sec: int) -> str:
        prompt = (
            "你是视频内容分析助手。基于多帧截图（可能是时间轴缩略图图集）、标题和简介，提炼视频的主要内容、节奏变化和观众可能关注点。"
            "请用观众视角描述，不要用作者视角。输出简洁中文摘要，不超过160字。"
            f"\n标题：{title}\n简介：{desc}\n时长(秒)：{duration_sec}"
        )
        image_items = [{"type": "image_url", "image_url": {"url": url}} for url in frame_image_urls]
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    *image_items,
                ],
            }
        ]
        return self.client.chat(model=self.glm_config.vision_model, messages=messages, temperature=0.2)

    def _generate_payload(
        self,
        title: str,
        desc: str,
        duration_sec: int,
        visual_summary: str,
    ) -> dict:
        output_schema = {
            "danmaku_text": "",
            "danmaku_time_sec": 0,
            "comment_text": "",
        }
        prompt = (
            "你是B站互动文案助手。请仅输出一个JSON对象，不要输出其它文本。"
            "要求：\n"
            "1) 生成1条弹幕（不超过18字），必须是观众视角，不要用UP主/作者自述口吻\n"
            "2) 给出该弹幕建议发送时间danmaku_time_sec（整数秒，范围1到视频时长）\n"
            "3) 生成1条评论（20-60字），必须是观众视角，表达观看体验与具体观察\n"
            "4) 文案自然、具体、不引战、不辱骂、不广告\n"
            "5) 禁止描述作者创作过程，禁止出现‘我作为作者/我做了/本视频制作’等表述\n"
            f"6) JSON键必须是: {list(output_schema.keys())}\n"
            f"标题: {title}\n简介: {desc}\n时长: {duration_sec}\n视觉摘要: {visual_summary}"
        )
        raw = self.client.chat(
            model=self.glm_config.language_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.4,
        )
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            cleaned = cleaned.replace("json", "", 1).strip()
        data = json.loads(cleaned)
        data["danmaku_time_sec"] = max(1, min(int(data.get("danmaku_time_sec", 1)), max(1, duration_sec)))
        return data

    def generate(
        self,
        task_id: str,
        video_url: str,
        route_mode: RouteMode,
        target: GenerationTarget,
    ) -> list[Candidate]:
        if route_mode != RouteMode.COLD:
            raise ValueError("v0.2.1 当前仅支持冷启动模式")
        video = self.collector.fetch_video_context(
            video_url,
            max_frame_images=self.cold_config.max_frame_images,
        )
        payload = self._load_cached_payload(video.bvid)
        if payload is None:
            visual_summary = self._analyze_visual(
                title=video.title,
                desc=video.desc,
                frame_image_urls=video.frame_image_urls or [video.cover_url],
                duration_sec=video.duration_sec,
            )
            payload = self._generate_payload(
                title=video.title,
                desc=video.desc,
                duration_sec=video.duration_sec,
                visual_summary=visual_summary,
            )
            self._save_cached_payload(video.bvid, payload)
        danmaku = Candidate(
            id=f"d_{uuid4().hex[:10]}",
            task_id=task_id,
            type=CandidateType.DANMAKU,
            text=payload["danmaku_text"],
            variants=[],
            suggested_time_sec=payload["danmaku_time_sec"],
            confidence=0.85,
        )
        comment = Candidate(
            id=f"c_{uuid4().hex[:10]}",
            task_id=task_id,
            type=CandidateType.COMMENT,
            text=payload["comment_text"],
            variants=[],
            confidence=0.85,
        )
        return [danmaku, comment]
