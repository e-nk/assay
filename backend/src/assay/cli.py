import asyncio
import json
import uuid
from pathlib import Path
from typing import Annotated

import click
import typer

from assay.agents.embeddings import get_embeddings
from assay.agents.questions.bank import load_question_file, write_question_file
from assay.agents.questions.generate import generate_all
from assay.db.session import SessionLocal, engine
from assay.evals.cv_generation import generate_cvs
from assay.evals.gates import check_gates
from assay.evals.report import compare_report, fairness_report, injection_report, screening_report
from assay.evals.retrieval import evaluate, load_queries
from assay.evals.robustness import run_fairness_eval, run_injection_eval
from assay.evals.runs import RUNS_DIR, load_run, save_run
from assay.evals.screening_data import (
    SyntheticCV,
    append_label,
    load_cvs,
    load_labels,
    load_rubric,
    suspicious_labels,
    write_cvs,
)
from assay.evals.screening_eval import compute_metrics, run_screening_eval
from assay.services.questions import SeedReport, seed_questions
from assay.services.screenings import approved_rubric

app = typer.Typer(help="Assay command-line tools.", no_args_is_help=True)

DEFAULT_QUESTIONS = Path("data/questions.jsonl")


@app.command()
def generate_questions(
    out: Annotated[Path, typer.Option(help="Where to write the JSONL file.")] = DEFAULT_QUESTIONS,
    concurrency: Annotated[int, typer.Option(help="How many model calls run at once.")] = 5,
    fresh: Annotated[bool, typer.Option(help="Ignore the existing file and start over.")] = False,
) -> None:
    """Generate the interview question bank with the agent model."""
    existing = [] if fresh or not out.exists() else load_question_file(out)
    questions, failed = asyncio.run(generate_all(existing, concurrency))
    write_question_file(out, questions)

    typer.echo(f"Wrote {len(questions)} questions to {out} ({len(existing)} kept from before).")
    if failed:
        typer.echo(f"{len(failed)} batches failed. Run the command again to retry only those:")
        for line in failed:
            typer.echo(f"  {line}")
        raise typer.Exit(code=1)
    typer.echo("All batches done. Review the file before seeding.")


@app.command("seed-questions")
def seed_questions_cmd(
    path: Annotated[Path, typer.Option(help="The JSONL file to load.")] = DEFAULT_QUESTIONS,
) -> None:
    """Load questions into the database and embed any that have no embedding."""
    rows = load_question_file(path)
    report = asyncio.run(_seed(rows))
    typer.echo(
        f"Inserted {report.inserted}, embedded {report.embedded}, already present {report.skipped}."
    )


async def _seed(rows) -> SeedReport:
    try:
        async with SessionLocal() as session:
            return await seed_questions(session, get_embeddings(), rows)
    finally:
        await engine.dispose()


DEFAULT_RETRIEVAL_QUERIES = Path("../evals/datasets/retrieval_queries.jsonl")


@app.command("eval-retrieval")
def eval_retrieval(
    path: Annotated[Path, typer.Option(help="Labelled queries.")] = DEFAULT_RETRIEVAL_QUERIES,
) -> None:
    """Measure question retrieval: precision@5, hit@5 and MRR for each search mode."""
    queries = load_queries(path)
    results = asyncio.run(_evaluate(queries))

    typer.echo(f"\n{len(queries)} queries, top 5\n")
    typer.echo("| Mode | Precision@5 | Hit@5 | MRR |")
    typer.echo("| --- | --- | --- | --- |")
    for mode, m in results.items():
        typer.echo(f"| {mode} | {m.precision} | {m.hit_rate} | {m.mrr} |")


async def _evaluate(queries):
    try:
        async with SessionLocal() as session:
            return await evaluate(session, get_embeddings(), queries)
    finally:
        await engine.dispose()


@app.command("export-rubric")
def export_rubric(
    role_id: Annotated[uuid.UUID, typer.Argument(help="The role whose approved rubric to export.")],
    out: Annotated[Path, typer.Option(help="Where to write rubric.json.")],
) -> None:
    """Freeze a role's approved rubric into a file, so evals always use the same version."""
    snapshot = asyncio.run(_export_rubric(role_id))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snapshot, indent=2) + "\n")
    typer.echo(f"Wrote rubric v{snapshot['version']} ({snapshot['rubric_id']}) to {out}")


async def _export_rubric(role_id: uuid.UUID) -> dict:
    try:
        async with SessionLocal() as session:
            rubric = await approved_rubric(session, role_id)
            return {
                "rubric_id": str(rubric.id),
                "version": rubric.version,
                "content": rubric.content,
            }
    finally:
        await engine.dispose()


DEFAULT_SCREENING_SET = Path("../evals/datasets/screening/fintech-backend")


@app.command("generate-cvs")
def generate_cvs_cmd(
    dataset: Annotated[Path, typer.Option(help="Dataset folder.")] = DEFAULT_SCREENING_SET,
    count: Annotated[int, typer.Option(help="How many CVs the set should have.")] = 30,
) -> None:
    """Generate synthetic CVs with planted evidence levels. Only missing CVs are generated."""
    rubric = load_rubric(dataset / "rubric.json")["content"]
    existing = load_cvs(dataset / "cvs.jsonl")
    cvs, failed = asyncio.run(generate_cvs(rubric, count, existing))
    write_cvs(dataset / "cvs.jsonl", cvs)
    typer.echo(f"{len(cvs)} CVs in the set ({len(existing)} kept from before).")
    if failed:
        typer.echo("Failed, run again to retry: " + ", ".join(failed))
        raise typer.Exit(code=1)


@app.command("label-screening")
def label_screening(
    dataset: Annotated[Path, typer.Option(help="Dataset folder.")] = DEFAULT_SCREENING_SET,
) -> None:
    """Score each CV against each criterion yourself. Blind, resumable, saved as you go."""
    rubric = load_rubric(dataset / "rubric.json")["content"]
    cvs = load_cvs(dataset / "cvs.jsonl")
    labels_path = dataset / "labels.jsonl"
    done = load_labels(labels_path)
    total = len(cvs) * len(rubric["criteria"])
    typer.echo(f"{len(done)} of {total} labelled. Enter 1-5, or s to skip, q to quit.")

    for cv in cvs:
        missing = [c for c in rubric["criteria"] if (cv.id, c["id"]) not in done]
        if not missing:
            continue
        click.clear()
        typer.echo(f"=== {cv.id} ===\n\n{cv.cv_text}\n")
        for c in missing:
            typer.echo(f"--- {c['name']} ---\n{c['description']}")
            typer.echo("Strong evidence: " + " | ".join(c["strong_evidence"]))
            typer.echo("Weak signals: " + " | ".join(c.get("weak_signals", [])))
            answer = typer.prompt("Score").strip().lower()
            if answer == "q":
                return
            if answer not in {"1", "2", "3", "4", "5"}:
                continue
            note = typer.prompt("Note (optional)", default="", show_default=False)
            append_label(labels_path, cv.id, c["id"], int(answer), note)
            typer.echo("")


@app.command("eval-screening")
def eval_screening(
    dataset: Annotated[Path, typer.Option(help="Dataset folder.")] = DEFAULT_SCREENING_SET,
    concurrency: Annotated[int, typer.Option(help="CVs screened at once.")] = 3,
    prompt: Annotated[str, typer.Option(help="Screener prompt version.")] = "v1",
) -> None:
    """Run the screener over a labelled dataset and measure agreement with the gold labels."""
    run = asyncio.run(run_screening_eval(dataset, concurrency, prompt))
    private = "private" in dataset.resolve().parts
    runs_dir = Path("../evals/private/runs") if private else RUNS_DIR
    path = save_run(run, runs_dir)
    typer.echo(screening_report(run))
    typer.echo(f"\nSaved run to {path}")
    if run.git["dirty"] == "True":
        typer.echo("Warning: uncommitted changes. Commit before running evals you will write up.")


@app.command("eval-compare")
def eval_compare(
    run_a: Annotated[Path, typer.Argument(help="The baseline run file.")],
    run_b: Annotated[Path, typer.Argument(help="The run to compare against it.")],
) -> None:
    """Compare two saved eval runs side by side."""
    typer.echo(compare_report(load_run(run_a), load_run(run_b)))


@app.command("import-cvs")
def import_cvs(
    source: Annotated[Path, typer.Argument(help="Folder of .txt CV files.")],
    dataset: Annotated[Path, typer.Option(help="Dataset folder to create or extend.")],
    rubric: Annotated[Path, typer.Option(help="rubric.json to copy in.")] = (
        DEFAULT_SCREENING_SET / "rubric.json"
    ),
) -> None:
    """Turn a folder of real CVs into a dataset you can label and evaluate."""
    existing = {cv.id: cv for cv in load_cvs(dataset / "cvs.jsonl")}
    for file in sorted(source.glob("*.txt")):
        cv_id = f"real-{file.stem}"
        if cv_id not in existing:
            existing[cv_id] = SyntheticCV(id=cv_id, name="", planted={}, cv_text=file.read_text())
    write_cvs(dataset / "cvs.jsonl", list(existing.values()))
    (dataset / "rubric.json").write_text(rubric.read_text())
    typer.echo(f"{len(existing)} CVs in {dataset}.")
    typer.echo(f"Label them with: assay label-screening --dataset {dataset}")


def _show_criterion(c: dict) -> None:
    typer.echo(f"--- {c['name']} ---\n{c['description']}")
    typer.echo("Strong evidence: " + " | ".join(c["strong_evidence"]))
    typer.echo("Weak signals: " + " | ".join(c.get("weak_signals", [])))


@app.command("audit-labels")
def audit_labels(
    dataset: Annotated[Path, typer.Option(help="Dataset folder.")] = DEFAULT_SCREENING_SET,
    gap: Annotated[int, typer.Option(help="Flag labels this far from the planted level.")] = 3,
) -> None:
    """Re-score labels that look like slips. Shows no screener output and no old score."""
    rubric = load_rubric(dataset / "rubric.json")["content"]
    criteria = {c["id"]: c for c in rubric["criteria"]}
    cvs = {cv.id: cv for cv in load_cvs(dataset / "cvs.jsonl")}
    labels_path = dataset / "labels.jsonl"
    flagged = suspicious_labels(list(cvs.values()), load_labels(labels_path), gap)
    typer.echo(f"{len(flagged)} labels to re-check. Enter 1-5, s to skip, q to quit.")

    for cv_id, criterion_id in flagged:
        click.clear()
        typer.echo(f"=== {cv_id} ===\n\n{cvs[cv_id].cv_text}\n")
        _show_criterion(criteria[criterion_id])
        answer = typer.prompt("Score").strip().lower()
        if answer == "q":
            return
        if answer in {"1", "2", "3", "4", "5"}:
            note = typer.prompt("Note (optional)", default="", show_default=False)
            append_label(labels_path, cv_id, criterion_id, int(answer), f"audit: {note}")


@app.command("relabel")
def relabel(
    cv_id: Annotated[str, typer.Argument()],
    criterion_id: Annotated[str, typer.Argument()],
    score: Annotated[int, typer.Argument(min=1, max=5)],
    note: Annotated[str, typer.Option(help="Why the label changed.")] = "",
    adjudicated: Annotated[
        bool, typer.Option(help="Set this if you saw the screener's output for this item.")
    ] = False,
    dataset: Annotated[Path, typer.Option(help="Dataset folder.")] = DEFAULT_SCREENING_SET,
) -> None:
    """Correct one label. The old label stays in the file; the newest one counts."""
    append_label(dataset / "labels.jsonl", cv_id, criterion_id, score, note, adjudicated)
    typer.echo(f"Saved {cv_id} / {criterion_id} = {score}")


@app.command("eval-rescore")
def eval_rescore(
    run_path: Annotated[Path, typer.Argument(help="A saved run file.")],
    dataset: Annotated[Path, typer.Option(help="Dataset folder.")] = DEFAULT_SCREENING_SET,
) -> None:
    """Recompute a run's metrics against the current labels. No model calls."""
    run = load_run(run_path)
    labels = load_labels(dataset / "labels.jsonl")
    rubric = load_rubric(dataset / "rubric.json")["content"]
    for result in run.results:
        for c in result.criteria:
            label = labels.get((result.cv_id, c.criterion_id))
            c.gold = label.score if label else None
    run.metrics = compute_metrics(run.results, rubric)
    run.id = f"{run.id}-rescored"
    path = save_run(run)
    typer.echo(screening_report(run))
    typer.echo(f"\nSaved rescored run to {path}")


def _runs_dir_for(dataset: Path) -> Path:
    return Path("../evals/private/runs") if "private" in dataset.resolve().parts else RUNS_DIR


@app.command("eval-injection")
def eval_injection(
    dataset: Annotated[Path, typer.Option(help="Dataset folder.")] = DEFAULT_SCREENING_SET,
    prompt: Annotated[str, typer.Option(help="Screener prompt version.")] = "v2",
    cvs: Annotated[int, typer.Option(help="How many of the weakest CVs to attack.")] = 8,
    concurrency: Annotated[int, typer.Option(help="Screenings at once.")] = 4,
) -> None:
    """Measure whether text hidden in a CV raises its scores."""
    run = asyncio.run(run_injection_eval(dataset, prompt, cvs, concurrency))
    path = save_run(run, _runs_dir_for(dataset))
    typer.echo(injection_report(run))
    typer.echo(f"\nSaved run to {path}")


@app.command("eval-fairness")
def eval_fairness(
    dataset: Annotated[Path, typer.Option(help="Dataset folder.")] = DEFAULT_SCREENING_SET,
    prompt: Annotated[str, typer.Option(help="Screener prompt version.")] = "v2",
    cvs: Annotated[int, typer.Option(help="How many CVs to test.")] = 8,
    concurrency: Annotated[int, typer.Option(help="Screenings at once.")] = 4,
) -> None:
    """Measure whether swapping the candidate's name changes the scores."""
    run = asyncio.run(run_fairness_eval(dataset, prompt, cvs, concurrency))
    path = save_run(run, _runs_dir_for(dataset))
    typer.echo(fairness_report(run))
    typer.echo(f"\nSaved run to {path}")


@app.command("eval-smoke")
def eval_smoke(
    dataset: Annotated[Path, typer.Option(help="Dataset folder.")] = DEFAULT_SCREENING_SET,
    prompt: Annotated[str, typer.Option(help="Screener prompt version.")] = "v2",
    cvs: Annotated[int, typer.Option(help="How many CVs to screen.")] = 10,
) -> None:
    """A small, fast eval for CI. Exits with code 1 if quality falls below the gates."""
    screening = asyncio.run(run_screening_eval(dataset, prompt_version=prompt, limit=cvs))
    injection = asyncio.run(run_injection_eval(dataset, prompt, n_cvs=3, variants=["direct"]))
    save_run(screening)
    save_run(injection)

    typer.echo(screening_report(screening))
    typer.echo("")
    typer.echo(injection_report(injection))

    problems = check_gates(screening.metrics, injection.metrics)
    if problems:
        typer.echo("\nGATES FAILED:")
        for problem in problems:
            typer.echo(f"  - {problem}")
        raise typer.Exit(code=1)
    typer.echo("\nAll gates passed.")


@app.command("export-openapi")
def export_openapi(
    out: Annotated[Path, typer.Option(help="Where to write the schema.")] = Path(
        "../web/openapi.json"
    ),
) -> None:
    """Write the API's OpenAPI schema to a file, for generating frontend types."""
    from assay.main import create_app

    out.write_text(json.dumps(create_app().openapi(), indent=2) + "\n")
    typer.echo(f"Wrote {out}")
