import asyncio
from pathlib import Path
from typing import Annotated

import typer

from assay.agents.embeddings import get_embeddings
from assay.agents.questions.bank import load_question_file, write_question_file
from assay.agents.questions.generate import generate_all
from assay.db.session import SessionLocal, engine
from assay.services.questions import SeedReport, seed_questions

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
