from __future__ import annotations

from datetime import datetime, timedelta

from bilifighter.config import RateLimitConfig
from bilifighter.domain.models import CandidateType, PublishStatus
from bilifighter.services.interfaces import PublishQueueRepository, PublisherClient, TaskRepository


class PublishService:
    def __init__(
        self,
        task_repo: TaskRepository,
        queue_repo: PublishQueueRepository,
        publisher_client: PublisherClient,
    ) -> None:
        self.task_repo = task_repo
        self.queue_repo = queue_repo
        self.publisher_client = publisher_client

    def run_once(self, task_id: str, rate_limit: RateLimitConfig) -> dict[str, int]:
        now = datetime.utcnow()
        pending = self.queue_repo.list_pending(task_id=task_id, now=now)
        task_video_url = self.task_repo.get_task_video_url(task_id)
        next_allowed = {
            CandidateType.DANMAKU: now,
            CandidateType.COMMENT: now,
        }

        for item in pending:
            if now < next_allowed[item.type]:
                continue
            try:
                if item.type == CandidateType.DANMAKU:
                    self.publisher_client.publish_danmaku(task_video_url, item.text, None)
                    next_allowed[item.type] = now + timedelta(seconds=rate_limit.danmaku_interval_sec)
                else:
                    self.publisher_client.publish_comment(task_video_url, item.text)
                    next_allowed[item.type] = now + timedelta(seconds=rate_limit.comment_interval_sec)
                item.status = PublishStatus.SENT
                item.sent_at = datetime.utcnow()
                item.fail_reason = None
            except Exception as exc:
                item.status = PublishStatus.FAILED
                item.fail_reason = str(exc)
            self.queue_repo.update(item)

        return self.queue_repo.stats(task_id)
