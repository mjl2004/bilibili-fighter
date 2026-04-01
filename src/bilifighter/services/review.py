from __future__ import annotations

from datetime import datetime
from hashlib import sha256
from uuid import uuid4

from bilifighter.domain.models import DecisionType, PublishQueueItem, ReviewAction
from bilifighter.services.interfaces import (
    CandidateRepository,
    PublishQueueRepository,
    ReviewRepository,
)


class ReviewService:
    def __init__(
        self,
        candidate_repo: CandidateRepository,
        review_repo: ReviewRepository,
        queue_repo: PublishQueueRepository,
    ) -> None:
        self.candidate_repo = candidate_repo
        self.review_repo = review_repo
        self.queue_repo = queue_repo

    def submit(self, task_id: str, actions: list[ReviewAction]) -> int:
        self.review_repo.save_actions(task_id=task_id, actions=actions)
        queue_items: list[PublishQueueItem] = []
        for action in actions:
            if action.decision not in (DecisionType.APPROVE, DecisionType.EDIT):
                continue
            candidate = self.candidate_repo.get(action.candidate_id)
            text = action.final_text or candidate.text
            dedupe_key = sha256(f"{task_id}:{candidate.type.value}:{text}".encode("utf-8")).hexdigest()
            queue_items.append(
                PublishQueueItem(
                    id=f"q_{uuid4().hex[:12]}",
                    task_id=task_id,
                    candidate_id=candidate.id,
                    dedupe_key=dedupe_key,
                    text=text,
                    type=candidate.type,
                    scheduled_at=datetime.utcnow(),
                )
            )
        self.queue_repo.enqueue(queue_items)
        return len(queue_items)
