from assay.evals.screening_data import append_label, load_labels, plan_profiles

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
