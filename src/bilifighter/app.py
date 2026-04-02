from __future__ import annotations

from bilifighter.config import RuntimeConfig
from bilifighter.infra.generator_glm_cold import GLMColdStartGenerator
from bilifighter.infra.generator_mock import SimpleRiskEvaluator
from bilifighter.infra.publisher_mock import MockPublisherClient
from bilifighter.infra.repositories_memory import (
    InMemoryCandidateRepository,
    InMemoryPublishQueueRepository,
    InMemoryReviewRepository,
    InMemoryTaskRepository,
)
from bilifighter.services.generation import GenerationService
from bilifighter.services.publish import PublishService
from bilifighter.services.review import ReviewService
from bilifighter.services.router import ThresholdRouteDecider


class AppContainer:
    def __init__(self, config: RuntimeConfig | None = None) -> None:
        self.config = config or RuntimeConfig()
        self.task_repo = InMemoryTaskRepository()
        self.candidate_repo = InMemoryCandidateRepository()
        self.review_repo = InMemoryReviewRepository()
        self.queue_repo = InMemoryPublishQueueRepository()

        self.route_decider = ThresholdRouteDecider()
        self.generator = GLMColdStartGenerator(self.config.glm, self.config.cold_start)
        self.risk_evaluator = SimpleRiskEvaluator()
        self.publisher_client = MockPublisherClient()

        self.generation_service = GenerationService(
            task_repo=self.task_repo,
            candidate_repo=self.candidate_repo,
            route_decider=self.route_decider,
            generator=self.generator,
            risk_evaluator=self.risk_evaluator,
        )
        self.review_service = ReviewService(
            candidate_repo=self.candidate_repo,
            review_repo=self.review_repo,
            queue_repo=self.queue_repo,
        )
        self.publish_service = PublishService(
            task_repo=self.task_repo,
            queue_repo=self.queue_repo,
            publisher_client=self.publisher_client,
        )
