from assay.evals.screening_data import (
    SyntheticCV,
    append_label,
    load_labels,
    plan_profiles,
    suspicious_labels,
)

CRITERIA = ["python_apis", "databases", "production"]


def test_profiles_are_reproducible():
    assert plan_profiles(CRITERIA, 10, seed=1) == plan_profiles(CRITERIA, 10, seed=1)


def test_profiles_stay_in_range_and_cover_levels():
    profiles = plan_profiles(CRITERIA, 30)
    levels = {level for profile in profiles for level in profile.values()}

    assert all(1 <= level <= 5 for level in levels)
    assert levels == {1, 2, 3, 4, 5}


def test_profiles_keep_criteria_within_two_levels():
    for profile in plan_profiles(CRITERIA, 30):
        assert max(profile.values()) - min(profile.values()) <= 2


def test_labels_are_appended_and_reloaded(tmp_path):
    path = tmp_path / "labels.jsonl"

    append_label(path, "cv-001", "databases", 4, "clear EXPLAIN work")
    append_label(path, "cv-001", "production", 2, "")
    labels = load_labels(path)

    assert set(labels) == {("cv-001", "databases"), ("cv-001", "production")}
    assert labels[("cv-001", "databases")].score == 4


def test_newest_label_wins(tmp_path):
    path = tmp_path / "labels.jsonl"
    append_label(path, "cv-001", "databases", 1, "slip")
    append_label(path, "cv-001", "databases", 4, "fixed", adjudicated=True)

    label = load_labels(path)[("cv-001", "databases")]

    assert (label.score, label.adjudicated) == (4, True)
    assert len(path.read_text().splitlines()) == 2  # the old label is still in the file


def test_suspicious_labels_uses_planted_gap(tmp_path):
    path = tmp_path / "labels.jsonl"
    cvs = [SyntheticCV(id="cv-001", name="A", planted={"apis": 5, "dbs": 3}, cv_text="x")]
    append_label(path, "cv-001", "apis", 1, "")  # gap 4: flagged
    append_label(path, "cv-001", "dbs", 2, "")  # gap 1: fine

    assert suspicious_labels(cvs, load_labels(path)) == [("cv-001", "apis")]
