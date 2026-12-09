from assay.evals.runs import EvalRun

METRIC_COLUMNS = ["n", "exact", "within_one", "mae", "bias", "spearman", "qwk"]


def _row(name: str, m: dict) -> str:
    return f"| {name} | " + " | ".join(str(m.get(k, "")) for k in METRIC_COLUMNS) + " |"


def screening_report(run: EvalRun) -> str:
    m = run.metrics
    lines = [
        f"## Screening eval: {run.id}",
        "",
        f"Commit `{run.git['commit']}` (dirty: {run.git['dirty']}), model `{run.config['model']}`, "
        f"rubric v{run.config['rubric_version']}, prompt `{run.config['prompt_sha']}`.",
        "",
        "| Scope | " + " | ".join(METRIC_COLUMNS) + " |",
        "| --- |" + " --- |" * len(METRIC_COLUMNS),
        _row("**overall**", m["overall"]),
        *(_row(cid, cm) for cid, cm in m["per_criterion"].items()),
        _row("planted vs gold", m["planted_vs_gold"]),
        "",
        f"**Recommendation agreement:** {m['recommendation']['agreement']} "
        f"over {m['recommendation']['n']} CVs",
        "",
    ]
    disagreements = [
        p for p in m["recommendation"]["pairs"] if p.split(" -> ")[0] != p.split(" -> ")[1]
    ]
    if disagreements:
        lines += ["Decision disagreements (yours -> screener's):", ""]
        lines += [f"- {p}" for p in disagreements]
        lines.append("")
    r, lat, tok = m["reliability"], m["latency_seconds"], m["tokens_per_cv"]
    lines += [
        f"**Reliability:** failure rate {r['failure_rate']}, first-try {r['first_try_rate']}, "
        f"crashed CVs {r['crashed_cvs']}",
        f"**Latency per CV:** median {lat.get('median')}s, p90 {lat.get('p90')}s",
        f"**Tokens per CV:** {tok['input']} in, {tok['output']} out",
    ]
    return "\n".join(lines)


def compare_report(a: EvalRun, b: EvalRun) -> str:
    def get(run: EvalRun, *path: str):
        value = run.metrics
        for key in path:
            value = value.get(key) if isinstance(value, dict) else None
        return value

    rows = [
        ("QWK", ("overall", "qwk")),
        ("Spearman", ("overall", "spearman")),
        ("Exact", ("overall", "exact")),
        ("Within one", ("overall", "within_one")),
        ("MAE", ("overall", "mae")),
        ("Bias", ("overall", "bias")),
        ("Recommendation agreement", ("recommendation", "agreement")),
        ("Failure rate", ("reliability", "failure_rate")),
        ("Median latency (s)", ("latency_seconds", "median")),
        ("Input tokens per CV", ("tokens_per_cv", "input")),
    ]
    lines = [
        f"| Metric | A: {a.config['model']} {a.config.get('prompt_version', 'v1')} "
        f"({a.git['commit']}) | B: {b.config['model']} {b.config.get('prompt_version', 'v1')} "
        f"({b.git['commit']}) | Change |",
    ]
    for name, path in rows:
        va, vb = get(a, *path), get(b, *path)
        delta = (
            round(vb - va, 3) if isinstance(va, int | float) and isinstance(vb, int | float) else ""
        )
        lines.append(f"| {name} | {va} | {vb} | {delta} |")
    return "\n".join(lines)
