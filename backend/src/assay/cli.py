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
from assay.evals.report import compare_report, screening_report
from assay.evals.retrieval import evaluate, load_queries
from assay.evals.runs import load_run, save_run
from assay.evals.screening_data import (
    SyntheticCV,
    append_label,
    load_cvs,
    load_labels,
    load_rubric,
    write_cvs,
)
from assay.evals.screening_eval import run_screening_eval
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
) -> None:
    """Run the screener over a labelled dataset and measure agreement with the gold labels."""
    run = asyncio.run(run_screening_eval(dataset, concurrency))
    path = save_run(run)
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
