from assay.agents.report.combine import INTERVIEW_WEIGHT, SCREENING_WEIGHT
from assay.main import create_app


def test_weights_sum_to_one():
    assert SCREENING_WEIGHT + INTERVIEW_WEIGHT == 1.0


def test_report_contract_exposes_the_weights():
    props = create_app().openapi()["components"]["schemas"]["ReportRead"]["properties"]
    assert "screening_weight" in props
    assert "interview_weight" in props
