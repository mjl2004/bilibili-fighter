from __future__ import annotations

import argparse
import json

from bilifighter.app import AppContainer
from bilifighter.config import load_runtime_config
from bilifighter.domain.models import DecisionType, ReviewAction, RouteMode


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="bilifighter", description="BiliFighter CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_generate = sub.add_parser("generate", help="Generate candidate danmaku/comments")
    p_generate.add_argument("--video-url", required=True)
    p_generate.add_argument("--config", default="config/runtime_config.json")
    p_generate.add_argument("--mode", default="cold", choices=["cold"])

    p_review = sub.add_parser("review", help="Review and queue candidates")
    p_review.add_argument("--task-id", required=True)
    p_review.add_argument("--approve-all", action="store_true")

    p_publish = sub.add_parser("publish", help="Publish approved queued items")
    p_publish.add_argument("--task-id", required=True)

    p_status = sub.add_parser("status", help="Show queue status")
    p_status.add_argument("--task-id", required=True)

    return parser


def run_generate(container: AppContainer, video_url: str, mode: str) -> None:
    task_id, route_mode, candidates = container.generation_service.generate(
        video_url=video_url,
        target=container.config.app.generation_target,
        requested_mode=RouteMode(mode),
    )
    payload = {
        "task_id": task_id,
        "route_mode": route_mode.value,
        "count": len(candidates),
        "candidates": [
            {
                "id": c.id,
                "type": c.type.value,
                "text": c.text,
                "variants": c.variants,
                "suggested_time_sec": c.suggested_time_sec,
                "confidence": c.confidence,
                "risk_flags": c.risk_flags,
            }
            for c in candidates
        ],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def run_review(container: AppContainer, task_id: str, approve_all: bool) -> None:
    if not approve_all:
        raise ValueError("当前 MVP 仅支持 --approve-all 快速审核路径")
    candidates = container.candidate_repo.list_by_task(task_id)
    actions = [
        ReviewAction(candidate_id=c.id, decision=DecisionType.APPROVE)
        for c in candidates
    ]
    queued = container.review_service.submit(task_id=task_id, actions=actions)
    print(json.dumps({"task_id": task_id, "queued": queued}, ensure_ascii=False))


def run_publish(container: AppContainer, task_id: str) -> None:
    stats = container.publish_service.run_once(task_id=task_id, rate_limit=container.config.app.rate_limit)
    print(json.dumps({"task_id": task_id, "stats": stats}, ensure_ascii=False))


def run_status(container: AppContainer, task_id: str) -> None:
    stats = container.queue_repo.stats(task_id)
    print(json.dumps({"task_id": task_id, "stats": stats}, ensure_ascii=False))


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "generate":
        try:
            runtime_config = load_runtime_config(args.config)
            container = AppContainer(config=runtime_config)
            run_generate(container=container, video_url=args.video_url, mode=args.mode)
        except Exception as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        return
    if args.command == "review":
        container = AppContainer()
        run_review(container=container, task_id=args.task_id, approve_all=args.approve_all)
        return
    if args.command == "publish":
        container = AppContainer()
        run_publish(container=container, task_id=args.task_id)
        return
    if args.command == "status":
        container = AppContainer()
        run_status(container=container, task_id=args.task_id)
        return
    raise ValueError(f"Unknown command: {args.command}")


if __name__ == "__main__":
    main()
