from datetime import UTC, datetime

import pytest

from assay.evals.metrics import agreement, latency_summary, quadratic_weighted_kappa
from assay.evals.runs import CriterionResult, CVResult, EvalRun, load_run, save_run
from assay.evals.screening_eval import compute_metrics, run_screening_eval

RUBRIC = {"criteria": [{"id": "apis", "weight": 0.6}, {"id": "dbs", "weight": 0.4}]}


def test_perfect_agreement():
    m = agreement([1, 2, 3, 4, 5], [1, 2, 3, 4, 5])

    assert (m["exact"], m["mae"], m["bias"], m["qwk"], m["spearman"]) == (1.0, 0.0, 0.0, 1.0, 1.0)


def test_bias_shows_direction():
    generous = agreement([2, 3, 4], [3, 4, 5])

    assert generous["bias"] == 1.0
    assert generous["within_one"] == 1.0
    assert generous["spearman"] == 1.0  # same order, shifted up


def test_qwk_punishes_big_misses_more():
    small = quadratic_weighted_kappa([1, 2, 3, 4, 5], [2, 2, 3, 4, 5])
    big = quadratic_weighted_kappa([1, 2, 3, 4, 5], [5, 2, 3, 4, 5])

    assert small > big


def test_spearman_is_none_when_scores_never_vary():
    assert agreement([3, 3, 3], [2, 3, 4])["spearman"] is None


def test_latency_summary():
    assert latency_summary([1.0, 2.0, 3.0, 4.0, 10.0]) == {"median": 3.0, "p90": 10.0}


def cv(cv_id, apis, dbs, recommendation, predicted_dbs=None) -> CVResult:
    def crit(cid, gold, pred):
        return CriterionResult(
            criterion_id=cid,
            gold=gold,
            predicted=pred,
            planted=gold,
            attempts=1 if pred else 3,
            evidence=[],
            reasoning="",
            error=None,
        )

    return CVResult(
        cv_id=cv_id,
        overall_score=None,
        recommendation=recommendation,
        seconds=1.0,
        tokens_in=100,
        tokens_out=20,
        error=None,
        criteria=[
            crit("apis", apis, apis),
            crit("dbs", dbs, predicted_dbs if predicted_dbs is not None else dbs),
        ],
    )


def test_compute_metrics_recommendation_and_reliability():
    results = [
        cv("cv-1", 5, 5, "advance"),  # gold overall 5.0 -> advance: agrees
        cv("cv-2", 2, 2, "review"),  # gold overall 2.0 -> decline: disagrees
        cv("cv-3", 4, 4, None, predicted_dbs=0),  # incomplete: left out of decisions
    ]
    results[2].criteria[1].predicted = None

    m = compute_metrics(results, RUBRIC)

    assert m["recommendation"]["n"] == 2
    assert m["recommendation"]["agreement"] == 0.5
    assert "decline -> review" in m["recommendation"]["pairs"]
    assert m["reliability"]["failure_rate"] == round(1 / 6, 3)


def test_run_round_trips_through_a_file(tmp_path, monkeypatch):
    monkeypatch.setattr("assay.evals.runs.RUNS_DIR", tmp_path)
    run = EvalRun(
        id="test-run",
        suite="screening",
        dataset="x",
        created_at=datetime.now(UTC),
        git={"commit": "abc123", "dirty": "False"},
        config={"model": "m"},
        results=[cv("cv-1", 5, 5, "advance")],
        metrics={"overall": {"n": 2}},
    )

    loaded = load_run(save_run(run))

    assert loaded == run


def test_compute_metrics_handles_no_results():
    m = compute_metrics([], RUBRIC)

    assert m["reliability"]["failure_rate"] is None
    assert m["tokens_per_cv"]["input"] is None


async def test_eval_refuses_an_empty_dataset(tmp_path):
    (tmp_path / "rubric.json").write_text('{"rubric_id": "x", "version": 1, "content": {}}')

    with pytest.raises(ValueError, match="No CVs"):
        await run_screening_eval(tmp_path)
