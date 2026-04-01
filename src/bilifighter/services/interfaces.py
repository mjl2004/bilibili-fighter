from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from bilifighter.config import GenerationTarget
from bilifighter.domain.models import Candidate, PublishQueueItem, ReviewAction, RouteMode


class CandidateGenerator(ABC):
    @abstractmethod
    def generate(
        self,
        task_id: str,
        video_url: str,
        route_mode: RouteMode,
        target: GenerationTarget,
    ) -> list[Candidate]:
        raise NotImplementedError


class RiskEvaluator(ABC):
    @abstractmethod
    def filter_candidates(self, candidates: list[Candidate]) -> list[Candidate]:
        raise NotImplementedError


class RouteDecider(ABC):
    @abstractmethod
    def decide(self, video_url: str, requested_mode: RouteMode) -> RouteMode:
        raise NotImplementedError


class PublisherClient(ABC):
    @abstractmethod
    def publish_danmaku(self, video_url: str, text: str, at_sec: int | None) -> None:
        raise NotImplementedError

    @abstractmethod
    def publish_comment(self, video_url: str, text: str) -> None:
        raise NotImplementedError


class TaskRepository(ABC):
    @abstractmethod
    def create_task(self, video_url: str, route_mode: RouteMode) -> str:
        raise NotImplementedError

    @abstractmethod
    def get_task_video_url(self, task_id: str) -> str:
        raise NotImplementedError


class CandidateRepository(ABC):
    @abstractmethod
    def save_candidates(self, candidates: list[Candidate]) -> None:
        raise NotImplementedError

    @abstractmethod
    def list_by_task(self, task_id: str) -> list[Candidate]:
        raise NotImplementedError

    @abstractmethod
    def get(self, candidate_id: str) -> Candidate:
        raise NotImplementedError


class ReviewRepository(ABC):
    @abstractmethod
    def save_actions(self, task_id: str, actions: list[ReviewAction]) -> None:
        raise NotImplementedError

    @abstractmethod
    def list_approved(self, task_id: str) -> list[ReviewAction]:
        raise NotImplementedError


class PublishQueueRepository(ABC):
    @abstractmethod
    def enqueue(self, items: list[PublishQueueItem]) -> None:
        raise NotImplementedError

    @abstractmethod
    def list_pending(self, task_id: str, now: datetime) -> list[PublishQueueItem]:
        raise NotImplementedError

    @abstractmethod
    def update(self, item: PublishQueueItem) -> None:
        raise NotImplementedError

    @abstractmethod
    def stats(self, task_id: str) -> dict[str, int]:
        raise NotImplementedError
