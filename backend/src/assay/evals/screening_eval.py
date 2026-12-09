import asyncio
import hashlib
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from langchain_core.callbacks import get_usage_metadata_callback

from assay.agents.screener.graph import build_screening_graph, recommend
from assay.agents.screener.prompts import PROMPTS
from assay.core.config import get_settings
from assay.evals.metrics import agreement, latency_summary
from assay.evals.runs import CriterionResult, CVResult, EvalRun, git_info
from assay.evals.screening_data import SyntheticCV, load_cvs, load_labels, load_rubric


async def _screen_one(
    graph, rubric, cv: SyntheticCV, labels, limit, prompt_version: str
) -> CVResult:
    async with limit:
        started = time.perf_counter()
        with get_usage_metadata_callback() as usage:
            try:
                result = await graph.ainvoke(
                    {"rubric": rubric, "cv_text": cv.cv_text, "prompt_version": prompt_version}
                )
                error = None
            except Exception as exc:
                result, error = None, f"{type(exc).__name__}: {exc}"
        seconds = time.perf_counter() - started

    scores = {s["criterion_id"]: s for s in result["scores"]} if result else {}
    criteria = []
    for c in rubric["criteria"]:
        s = scores.get(c["id"], {})
        label = labels.get((cv.id, c["id"]))
        criteria.append(
            CriterionResult(
                criterion_id=c["id"],
                gold=label.score if label else None,
                predicted=s.get("score"),
                planted=cv.planted.get(c["id"]),
                attempts=s.get("attempts"),
                evidence=s.get("evidence", []),
                reasoning=s.get("reasoning", ""),
                error=s.get("error"),
            )
        )
    return CVResult(
        cv_id=cv.id,
        overall_score=result["overall_score"] if result else None,
        recommendation=result["recommendation"] if result else None,
        seconds=round(seconds, 2),
        tokens_in=sum(u["input_tokens"] for u in usage.usage_metadata.values()),
        tokens_out=sum(u["output_tokens"] for u in usage.usage_metadata.values()),
        error=error,
        criteria=criteria,
    )


def _share(count: int, total: int) -> float | None:
    return round(count / total, 3) if total else None


def compute_metrics(results: list[CVResult], rubric: dict[str, Any]) -> dict[str, Any]:
    scored = [
        c for r in results for c in r.criteria if c.gold is not None and c.predicted is not None
    ]

    per_criterion = {}
    for crit in rubric["criteria"]:
        group = [c for c in scored if c.criterion_id == crit["id"]]
        per_criterion[crit["id"]] = agreement([c.gold for c in group], [c.predicted for c in group])

    planted = [c for r in results for c in r.criteria if c.gold is not None and c.planted]
    weights = {c["id"]: c["weight"] for c in rubric["criteria"]}

    decisions = []
    for r in results:
        golds = {c.criterion_id: c.gold for c in r.criteria}
        if r.recommendation and all(g is not None for g in golds.values()):
            gold_overall = sum(weights[cid] * g for cid, g in golds.items())
            decisions.append((recommend(gold_overall), r.recommendation))

    all_criteria = [c for r in results for c in r.criteria]
    return {
        "overall": agreement([c.gold for c in scored], [c.predicted for c in scored]),
        "per_criterion": per_criterion,
        "recommendation": {
            "n": len(decisions),
            "agreement": round(sum(g == p for g, p in decisions) / len(decisions), 3)
            if decisions
            else None,
            "pairs": sorted(f"{g} -> {p}" for g, p in decisions),
        },
        "planted_vs_gold": agreement([c.gold for c in planted], [c.planted for c in planted]),
        "reliability": {
            "failure_rate": _share(
                sum(c.predicted is None for c in all_criteria), len(all_criteria)
            ),
            "first_try_rate": _share(sum(c.attempts == 1 for c in all_criteria), len(all_criteria)),
            "crashed_cvs": sum(r.error is not None for r in results),
        },
        "latency_seconds": latency_summary([r.seconds for r in results]),
        "tokens_per_cv": {
            "input": round(sum(r.tokens_in for r in results) / len(results)) if results else None,
            "output": round(sum(r.tokens_out for r in results) / len(results)) if results else None,
        },
    }


async def run_screening_eval(
    dataset: Path, concurrency: int = 3, prompt_version: str = "v1", limit: int | None = None
) -> EvalRun:
    rubric = load_rubric(dataset / "rubric.json")
    cvs = load_cvs(dataset / "cvs.jsonl")[:limit] if limit else load_cvs(dataset / "cvs.jsonl")
    labels = load_labels(dataset / "labels.jsonl")
    if not cvs:
        raise ValueError(
            f"No CVs in {dataset / 'cvs.jsonl'}. Run import-cvs or generate-cvs first."
        )
    if not labels:
        raise ValueError(f"No labels in {dataset / 'labels.jsonl'}. Run label-screening first.")
    settings = get_settings()

    graph = build_screening_graph()
    limit = asyncio.Semaphore(concurrency)
    results = await asyncio.gather(
        *(_screen_one(graph, rubric["content"], cv, labels, limit, prompt_version) for cv in cvs)
    )

    created = datetime.now(UTC)
    run = EvalRun(
        id=f"{created:%Y%m%d-%H%M%S}-screening-{dataset.name}-{settings.agent_model}-{prompt_version}",
        suite="screening",
        dataset=str(dataset),
        created_at=created,
        git=git_info(),
        config={
            "model": settings.agent_model,
            "provider": settings.agent_provider,
            "structured_output_method": settings.structured_output_method,
            "prompt_version": prompt_version,
            "prompt_sha": hashlib.sha256(PROMPTS[prompt_version].encode()).hexdigest()[:12],
            "rubric_id": rubric["rubric_id"],
            "rubric_version": rubric["version"],
            "concurrency": concurrency,
        },
        results=list(results),
    )
    run.metrics = compute_metrics(run.results, rubric["content"])
    return run
