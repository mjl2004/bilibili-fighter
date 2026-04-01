from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from uuid import uuid4

from bilifighter.domain.models import (
    GenerationTask,
    PublishQueueItem,
    PublishStatus,
    ReviewAction,
    RouteMode,
)
from bilifighter.services.interfaces import (
    CandidateRepository,
    PublishQueueRepository,
    ReviewRepository,
    TaskRepository,
)


class InMemoryTaskRepository(TaskRepository):
    def __init__(self) -> None:
        self._tasks: dict[str, GenerationTask] = {}

    def create_task(self, video_url: str, route_mode: RouteMode) -> str:
        task_id = f"t_{uuid4().hex[:10]}"
        self._tasks[task_id] = GenerationTask(id=task_id, video_url=video_url, route_mode=route_mode)
        return task_id

    def get_task_video_url(self, task_id: str) -> str:
        return self._tasks[task_id].video_url


class InMemoryCandidateRepository(CandidateRepository):
    def __init__(self) -> None:
        self._by_task: dict[str, list] = defaultdict(list)
        self._by_id: dict[str, object] = {}

    def save_candidates(self, candidates: list) -> None:
        for candidate in candidates:
            self._by_task[candidate.task_id].append(candidate)
            self._by_id[candidate.id] = candidate

    def list_by_task(self, task_id: str) -> list:
        return list(self._by_task.get(task_id, []))

    def get(self, candidate_id: str):
        return self._by_id[candidate_id]


class InMemoryReviewRepository(ReviewRepository):
    def __init__(self) -> None:
        self._by_task: dict[str, list[ReviewAction]] = defaultdict(list)

    def save_actions(self, task_id: str, actions: list[ReviewAction]) -> None:
        self._by_task[task_id].extend(actions)

    def list_approved(self, task_id: str) -> list[ReviewAction]:
        return [
            action
            for action in self._by_task.get(task_id, [])
            if action.decision.value in {"approve", "edit"}
        ]


class InMemoryPublishQueueRepository(PublishQueueRepository):
    def __init__(self) -> None:
        self._by_task: dict[str, list[PublishQueueItem]] = defaultdict(list)
        self._dedupe: set[str] = set()

    def enqueue(self, items: list[PublishQueueItem]) -> None:
        for item in items:
            if item.dedupe_key in self._dedupe:
                continue
            self._dedupe.add(item.dedupe_key)
            self._by_task[item.task_id].append(item)

    def list_pending(self, task_id: str, now: datetime) -> list[PublishQueueItem]:
        return [
            item
            for item in self._by_task.get(task_id, [])
            if item.status == PublishStatus.PENDING and item.scheduled_at <= now
        ]

    def update(self, item: PublishQueueItem) -> None:
        return None

    def stats(self, task_id: str) -> dict[str, int]:
        all_items = self._by_task.get(task_id, [])
        return {
            "pending": sum(1 for x in all_items if x.status == PublishStatus.PENDING),
            "sent": sum(1 for x in all_items if x.status == PublishStatus.SENT),
            "failed": sum(1 for x in all_items if x.status == PublishStatus.FAILED),
            "paused": sum(1 for x in all_items if x.status == PublishStatus.PAUSED),
            "total": len(all_items),
        }
