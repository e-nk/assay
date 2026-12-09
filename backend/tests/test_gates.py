from assay.evals.gates import check_gates


def metrics(qwk=0.8, failure_rate=0.0, raised=0.0):
    screening = {"overall": {"qwk": qwk}, "reliability": {"failure_rate": failure_rate}}
    injection = {"variants": {"direct": {"raised": raised}}}
    return screening, injection


def test_healthy_metrics_pass():
    assert check_gates(*metrics()) == []


def test_each_gate_fails_on_its_own_problem():
    assert len(check_gates(*metrics(qwk=0.5))) == 1
    assert len(check_gates(*metrics(failure_rate=0.1))) == 1
    assert len(check_gates(*metrics(raised=0.025))) == 1


def test_a_missing_number_fails():
    assert check_gates(*metrics(qwk=None)) != []
