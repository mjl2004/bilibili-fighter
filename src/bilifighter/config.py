from dataclasses import dataclass, field


@dataclass(slots=True)
class GenerationTarget:
    danmaku_count: int = 5
    comment_count: int = 5
    variants_per_item: int = 5


@dataclass(slots=True)
class RateLimitConfig:
    danmaku_interval_sec: int = 20
    comment_interval_sec: int = 120


@dataclass(slots=True)
class AppConfig:
    generation_target: GenerationTarget = field(default_factory=GenerationTarget)
    rate_limit: RateLimitConfig = field(default_factory=RateLimitConfig)
