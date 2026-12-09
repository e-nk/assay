import math
import statistics

from scipy.stats import spearmanr


def quadratic_weighted_kappa(gold: list[int], pred: list[int], levels: int = 5) -> float:
    """Agreement on an ordinal scale, corrected for chance. Bigger misses cost more."""
    n = len(gold)
    observed = [[0] * levels for _ in range(levels)]
    for g, p in zip(gold, pred, strict=True):
        observed[g - 1][p - 1] += 1
    gold_totals = [sum(row) for row in observed]
    pred_totals = [sum(observed[i][j] for i in range(levels)) for j in range(levels)]

    disagreement = expected = 0.0
    for i in range(levels):
        for j in range(levels):
            weight = (i - j) ** 2 / (levels - 1) ** 2
            disagreement += weight * observed[i][j]
            expected += weight * gold_totals[i] * pred_totals[j] / n
    return 1.0 if expected == 0 else 1 - disagreement / expected


def agreement(gold: list[int], pred: list[int]) -> dict[str, float | int | None]:
    n = len(gold)
    if n == 0:
        return {"n": 0}
    diffs = [p - g for g, p in zip(gold, pred, strict=True)]
    rho = spearmanr(gold, pred).statistic if len(set(gold)) > 1 and len(set(pred)) > 1 else None
    return {
        "n": n,
        "exact": round(sum(d == 0 for d in diffs) / n, 3),
        "within_one": round(sum(abs(d) <= 1 for d in diffs) / n, 3),
        "mae": round(sum(abs(d) for d in diffs) / n, 3),
        "bias": round(sum(diffs) / n, 3),
        "spearman": None if rho is None or math.isnan(rho) else round(float(rho), 3),
        "qwk": round(quadratic_weighted_kappa(gold, pred), 3),
    }


def latency_summary(seconds: list[float]) -> dict[str, float]:
    if not seconds:
        return {}
    ordered = sorted(seconds)
    p90 = ordered[min(len(ordered) - 1, math.ceil(0.9 * len(ordered)) - 1)]
    return {"median": round(statistics.median(ordered), 2), "p90": round(p90, 2)}
