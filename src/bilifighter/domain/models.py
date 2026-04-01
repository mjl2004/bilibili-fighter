from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class CandidateType(str, Enum):
    DANMAKU = "danmaku"
    COMMENT = "comment"


class RouteMode(str, Enum):
    COLD = "cold"
    HOT = "hot"
    HYBRID = "hybrid"
    AUTO = "auto"


class DecisionType(str, Enum):
    APPROVE = "approve"
    REJECT = "reject"
    EDIT = "edit"


class PublishStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    PAUSED = "paused"


@dataclass(slots=True)
class Candidate:
    id: str
    task_id: str
    type: CandidateType
    text: str
    variants: list[str]
    confidence: float
    suggested_time_sec: int | None = None
    risk_flags: list[str] = field(default_factory=list)


@dataclass(slots=True)
class GenerationTask:
    id: str
    video_url: str
    route_mode: RouteMode
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(slots=True)
class ReviewAction:
    candidate_id: str
    decision: DecisionType
    final_text: str | None = None
    publish_time_sec: int | None = None


@dataclass(slots=True)
class PublishQueueItem:
    id: str
    task_id: str
    candidate_id: str
    dedupe_key: str
    text: str
    type: CandidateType
    scheduled_at: datetime
    status: PublishStatus = PublishStatus.PENDING
    sent_at: datetime | None = None
    fail_reason: str | None = None
