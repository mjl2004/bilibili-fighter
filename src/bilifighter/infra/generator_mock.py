from __future__ import annotations

from __future__ import annotations

from uuid import uuid4

from bilifighter.config import GenerationTarget
from bilifighter.domain.models import Candidate, CandidateType, RouteMode
from bilifighter.services.interfaces import CandidateGenerator, RiskEvaluator


class MockCandidateGenerator(CandidateGenerator):
    def generate(
        self,
        task_id: str,
        video_url: str,
        route_mode: RouteMode,
        target: GenerationTarget,
    ) -> list[Candidate]:
        candidates: list[Candidate] = []
        for idx in range(target.danmaku_count):
            base = f"这段节奏真舒服 {idx + 1}"
            candidates.append(
                Candidate(
                    id=f"d_{uuid4().hex[:10]}",
                    task_id=task_id,
                    type=CandidateType.DANMAKU,
                    text=base,
                    variants=[f"{base} 变体{n}" for n in range(1, target.variants_per_item + 1)],
                    suggested_time_sec=15 * (idx + 1),
                    confidence=0.8,
                )
            )
        for idx in range(target.comment_count):
            base = f"整体观感在线，后半段更稳 {idx + 1}"
            candidates.append(
                Candidate(
                    id=f"c_{uuid4().hex[:10]}",
                    task_id=task_id,
                    type=CandidateType.COMMENT,
                    text=base,
                    variants=[f"{base} 变体{n}" for n in range(1, target.variants_per_item + 1)],
                    confidence=0.82,
                )
            )
        return candidates


class SimpleRiskEvaluator(RiskEvaluator):
    def __init__(self, banned_keywords: list[str] | None = None) -> None:
        self.banned_keywords = banned_keywords or ["广告", "引流", "辱骂"]

    def filter_candidates(self, candidates: list[Candidate]) -> list[Candidate]:
        filtered: list[Candidate] = []
        for candidate in candidates:
            if any(word in candidate.text for word in self.banned_keywords):
                continue
            filtered.append(candidate)
        return filtered
