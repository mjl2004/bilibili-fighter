from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class GenerationTarget:
    danmaku_count: int = 1
    comment_count: int = 1
    variants_per_item: int = 0


@dataclass
class RateLimitConfig:
    danmaku_interval_sec: int = 20
    comment_interval_sec: int = 120


@dataclass
class AppConfig:
    generation_target: GenerationTarget = field(default_factory=GenerationTarget)
    rate_limit: RateLimitConfig = field(default_factory=RateLimitConfig)


@dataclass
class GLMConfig:
    api_key: str = ""
    base_url: str = "https://open.bigmodel.cn/api/paas/v4"
    language_model: str = "glm-4.7-flash"
    vision_model: str = "glm-4.6v-flash"
    timeout_sec: int = 60
    max_retries: int = 3
    retry_backoff_sec: float = 1.2
    min_request_interval_sec: float = 1.1


@dataclass
class ColdStartConfig:
    max_frame_images: int = 4
    cache_enabled: bool = True
    cache_ttl_sec: int = 900
    cache_dir: str = ".cache/cold_start"


@dataclass
class RuntimeConfig:
    app: AppConfig = field(default_factory=AppConfig)
    glm: GLMConfig = field(default_factory=GLMConfig)
    cold_start: ColdStartConfig = field(default_factory=ColdStartConfig)


def load_runtime_config(config_path: str | None) -> RuntimeConfig:
    if not config_path:
        return RuntimeConfig()
    path = Path(config_path)
    if not path.exists():
        raise ValueError(f"配置文件不存在：{config_path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"配置文件JSON格式错误：{config_path}") from exc
    app_raw = raw.get("app", {})
    glm_raw = raw.get("glm", {})
    cold_raw = raw.get("cold_start", {})
    return RuntimeConfig(
        app=AppConfig(
            generation_target=GenerationTarget(**app_raw.get("generation_target", {})),
            rate_limit=RateLimitConfig(**app_raw.get("rate_limit", {})),
        ),
        glm=GLMConfig(**glm_raw),
        cold_start=ColdStartConfig(**cold_raw),
    )
