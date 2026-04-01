from bilifighter.config import GenerationTarget
from bilifighter.domain.models import Candidate, RouteMode
from bilifighter.services.interfaces import (
    CandidateGenerator,
    CandidateRepository,
    RiskEvaluator,
    RouteDecider,
    TaskRepository,
)


class GenerationService:
    def __init__(
        self,
        task_repo: TaskRepository,
        candidate_repo: CandidateRepository,
        route_decider: RouteDecider,
        generator: CandidateGenerator,
        risk_evaluator: RiskEvaluator,
    ) -> None:
        self.task_repo = task_repo
        self.candidate_repo = candidate_repo
        self.route_decider = route_decider
        self.generator = generator
        self.risk_evaluator = risk_evaluator

    def generate(
        self,
        video_url: str,
        target: GenerationTarget,
        requested_mode: RouteMode = RouteMode.AUTO,
    ) -> tuple[str, RouteMode, list[Candidate]]:
        resolved_mode = self.route_decider.decide(video_url=video_url, requested_mode=requested_mode)
        task_id = self.task_repo.create_task(video_url=video_url, route_mode=resolved_mode)
        raw = self.generator.generate(
            task_id=task_id,
            video_url=video_url,
            route_mode=resolved_mode,
            target=target,
        )
        filtered = self.risk_evaluator.filter_candidates(raw)
        self.candidate_repo.save_candidates(filtered)
        return task_id, resolved_mode, filtered
