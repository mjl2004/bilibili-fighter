from __future__ import annotations

import json
import re
from dataclasses import dataclass
from urllib.error import HTTPError
from urllib import parse, request


@dataclass
class VideoContext:
    video_url: str
    bvid: str
    title: str
    desc: str
    duration_sec: int
    cover_url: str
    cid: int
    frame_image_urls: list[str]


class BilibiliCollector:
    _bvid_pattern = re.compile(r"BV[0-9A-Za-z]+")

    def parse_bvid(self, video_url: str) -> str:
        found = self._bvid_pattern.search(video_url)
        if not found:
            raise ValueError("无法从视频链接中解析 BV 号")
        return found.group(0)

    def _normalize_url(self, url: str) -> str:
        if url.startswith("//"):
            return f"https:{url}"
        return url

    def _fetch_videoshot_images(self, bvid: str, cid: int, max_count: int) -> list[str]:
        api = f"https://api.bilibili.com/x/player/videoshot?{parse.urlencode({'bvid': bvid, 'cid': cid, 'index': 1})}"
        req = request.Request(
            api,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
                "Referer": "https://www.bilibili.com/",
                "Accept": "application/json, text/plain, */*",
            },
        )
        try:
            with request.urlopen(req, timeout=20) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
        except HTTPError:
            return []
        if raw.get("code") not in (0, None):
            return []
        images = ((raw.get("data") or {}).get("image") or [])[:max_count]
        return [self._normalize_url(url) for url in images if url]

    def fetch_video_context(self, video_url: str, max_frame_images: int = 4) -> VideoContext:
        bvid = self.parse_bvid(video_url)
        api = f"https://api.bilibili.com/x/web-interface/view?{parse.urlencode({'bvid': bvid})}"
        req = request.Request(
            api,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
                "Referer": "https://www.bilibili.com/",
                "Accept": "application/json, text/plain, */*",
            },
        )
        try:
            with request.urlopen(req, timeout=20) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
        except HTTPError as exc:
            if exc.code == 412:
                raise ValueError("B站接口返回 412（风控拦截），请稍后重试或更换网络环境") from exc
            raise ValueError(f"B站视频信息获取失败，HTTP状态码：{exc.code}") from exc
        data = raw.get("data") or {}
        if raw.get("code") not in (0, None):
            raise ValueError(f"B站接口返回异常：code={raw.get('code')} message={raw.get('message')}")
        if not data:
            raise ValueError("B站视频信息获取失败")
        pages = data.get("pages") or []
        cid = int((pages[0] or {}).get("cid", 0) if pages else 0)
        frame_urls = self._fetch_videoshot_images(bvid=bvid, cid=cid, max_count=max_frame_images) if cid else []
        cover_url = self._normalize_url(data.get("pic", ""))
        if cover_url and cover_url not in frame_urls:
            frame_urls = [cover_url, *frame_urls]
        frame_urls = frame_urls[:max(1, max_frame_images)]
        return VideoContext(
            video_url=video_url,
            bvid=bvid,
            title=data.get("title", ""),
            desc=data.get("desc", ""),
            duration_sec=int(data.get("duration", 0) or 0),
            cover_url=cover_url,
            cid=cid,
            frame_image_urls=frame_urls,
        )
