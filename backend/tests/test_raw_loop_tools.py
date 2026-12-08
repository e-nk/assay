import pytest

from assay.agents import raw_loop


def test_record_score_rejects_invented_evidence():
    with pytest.raises(ValueError, match="exact quote"):
        raw_loop.record_score("databases", 4, "Led a team of 20 DBAs", "strong")


def test_record_score_accepts_a_real_quote():
    raw_loop.SCORES.clear()
    result = raw_loop.record_score("databases", 4, "Wrote Alembic migrations", "migrations")
    assert result == "Recorded databases: 4/5"


def test_run_tool_turns_exceptions_into_errors():
    output, is_error = raw_loop.run_tool("read_cv_section", {"section": "hobbies"})
    assert is_error
    assert "Unknown section" in output
