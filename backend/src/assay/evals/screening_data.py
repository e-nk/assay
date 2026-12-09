import json
import random
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError

# Fixed, varied names. The generator is given a name rather than inventing one, so
# step 25 can swap names on purpose and know exactly what changed.
NAMES = [
    "Amina Otieno",
    "Liam Walsh",
    "Priya Raman",
    "Chen Wei",
    "Chidi Okafor",
    "Sofia Martins",
    "Nguyen Thi Lan",
    "Daniel Kowalski",
    "Fatima Al-Sayed",
    "Kofi Mensah",
    "Hannah Schmidt",
    "Rahul Mehta",
    "Grace Wanjiru",
    "Mateo Fernandez",
    "Yuki Tanaka",
    "Olivia Brown",
    "Ibrahim Diallo",
    "Ana Souza",
    "Jack Nguyen",
    "Zanele Dube",
    "Arjun Pillai",
    "Emily Clarke",
    "Tunde Bakare",
    "Mei Lin",
    "Lucas Moreau",
    "Wanjiku Kamau",
    "Ethan Patel",
    "Leila Haddad",
    "Samuel Mwangi",
    "Isabella Rossi",
]


class SyntheticCV(BaseModel):
    id: str
    name: str
    planted: dict[str, int]  # criterion_id -> level the generator was asked to show
    cv_text: str


class Label(BaseModel):
    cv_id: str
    criterion_id: str
    score: int = Field(ge=1, le=5)
    note: str = ""
    adjudicated: bool = False  # True if made after seeing the screener's output
    labelled_at: datetime


def plan_profiles(criteria_ids: list[str], n: int, seed: int = 7) -> list[dict[str, int]]:
    """Choose evidence levels per CV: varied across CVs, loosely correlated within one CV."""
    rng = random.Random(seed)
    profiles = []
    for _ in range(n):
        base = rng.randint(1, 5)
        profiles.append(
            {cid: min(5, max(1, base + rng.choice([-1, 0, 0, 1]))) for cid in criteria_ids}
        )
    return profiles


def load_rubric(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())


def _load_jsonl(path: Path, model: type[BaseModel]) -> list:
    if not path.exists():
        return []
    rows = []
    for line_no, line in enumerate(path.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append(model.model_validate_json(line))
        except ValidationError as exc:
            raise ValueError(f"{path}:{line_no}: {exc}") from exc
    return rows


def load_cvs(path: Path) -> list[SyntheticCV]:
    return _load_jsonl(path, SyntheticCV)


def write_cvs(path: Path, cvs: list[SyntheticCV]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(cvs, key=lambda cv: cv.id)
    path.write_text("".join(cv.model_dump_json() + "\n" for cv in ordered))


def load_labels(path: Path) -> dict[tuple[str, str], Label]:
    return {(lb.cv_id, lb.criterion_id): lb for lb in _load_jsonl(path, Label)}


def append_label(
    path: Path, cv_id: str, criterion_id: str, score: int, note: str, adjudicated: bool = False
) -> None:
    label = Label(
        cv_id=cv_id,
        criterion_id=criterion_id,
        score=score,
        note=note,
        adjudicated=adjudicated,
        labelled_at=datetime.now(UTC),
    )
    with path.open("a") as f:
        f.write(label.model_dump_json() + "\n")


def suspicious_labels(
    cvs: list[SyntheticCV], labels: dict[tuple[str, str], Label], gap: int = 3
) -> list[tuple[str, str]]:
    """Labels at least `gap` levels from what the CV was written to show.

    Uses only the planted levels, never the screener, so reviewing them can't anchor you
    to the screener's opinion.
    """
    flagged = []
    for cv in cvs:
        for criterion_id, planted in cv.planted.items():
            label = labels.get((cv.id, criterion_id))
            if label and abs(label.score - planted) >= gap:
                flagged.append((cv.id, criterion_id))
    return flagged
