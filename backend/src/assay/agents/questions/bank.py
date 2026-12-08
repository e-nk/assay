import json
from pathlib import Path

from pydantic import ValidationError

from assay.agents.questions.schemas import QuestionSeed


def load_question_file(path: Path) -> list[QuestionSeed]:
    """Read and validate questions.jsonl. Errors name the line, so they are easy to fix."""
    rows: list[QuestionSeed] = []
    seen: set[str] = set()
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = QuestionSeed.model_validate_json(line)
        except ValidationError as exc:
            raise ValueError(f"{path}:{line_no}: {exc}") from exc
        key = row.prompt.casefold()
        if key in seen:
            raise ValueError(f"{path}:{line_no}: Duplicate prompt: {row.prompt}")
        seen.add(key)
        rows.append(row)
    return rows


def write_question_file(path: Path, questions: list[QuestionSeed]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = (json.dumps(q.model_dump(), ensure_ascii=False) for q in questions)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def embedding_text(topic: str, prompt: str, good_signals: list[str]) -> str:
    """The text we embed: richer than the prompt alone, so searches match on substance."""
    signals = "; ".join(good_signals)
    text = f"{topic.replace('_', ' ')}. {prompt}"
    return f"{text} Strong answers mention: {signals}" if signals else text
