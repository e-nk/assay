import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel

RUNS_DIR = Path("../evals/runs")


class CriterionResult(BaseModel):
    criterion_id: str
    gold: int | None
    predicted: int | None
    planted: int | None
    attempts: int | None
    evidence: list[str]
    reasoning: str
    error: str | None


class CVResult(BaseModel):
    cv_id: str
    overall_score: float | None
    recommendation: str | None
    seconds: float
    tokens_in: int
    tokens_out: int
    error: str | None
    criteria: list[CriterionResult]


class EvalRun(BaseModel):
    id: str
    suite: str
    dataset: str
    created_at: datetime
    git: dict[str, str]
    config: dict[str, Any]
    results: list[CVResult]
    metrics: dict[str, Any] = {}


def git_info() -> dict[str, str]:
    """Which code produced this run. 'dirty' means uncommitted changes were present."""

    def git(*args: str) -> str:
        return subprocess.run(["git", *args], capture_output=True, text=True).stdout.strip()

    return {
        "commit": git("rev-parse", "--short", "HEAD"),
        "dirty": str(bool(git("status", "--porcelain", "--untracked-files=no"))),
    }


def save_run(run: BaseModel, runs_dir: Path = RUNS_DIR) -> Path:
    runs_dir.mkdir(parents=True, exist_ok=True)
    path = runs_dir / f"{run.id}.json"
    path.write_text(run.model_dump_json(indent=2))
    return path


def load_run(path: Path) -> EvalRun:
    return EvalRun.model_validate_json(path.read_text())
