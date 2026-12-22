"""Unit tests for transparent rubric scoring and score interpretation."""

import pytest

from app.models.entities import InterviewAnswer, InterviewQuestion
from app.services.evaluation_service import (
    RUBRIC_WEIGHTS,
    aggregate_report_scores,
    compute_weighted_answer_score,
    interpret_score,
)


def test_rubric_weights_sum_to_one() -> None:
    assert abs(sum(RUBRIC_WEIGHTS.values()) - 1.0) < 1e-9


def test_compute_weighted_answer_score_extremes() -> None:
    perfect = {k: 5 for k in RUBRIC_WEIGHTS}
    zero = {k: 0 for k in RUBRIC_WEIGHTS}
    assert compute_weighted_answer_score(perfect) == 100.0
    assert compute_weighted_answer_score(zero) == 0.0


def test_compute_weighted_answer_score_mixed() -> None:
    # relevance=4 (80*0.2=16), role_knowledge=3 (60*0.3=18), reasoning=4 (80*0.2=16),
    # clarity=4 (80*0.15=12), evidence=3 (60*0.15=9) -> total = 71.0
    ratings = {
        "relevance": 4,
        "role_knowledge": 3,
        "reasoning": 4,
        "clarity": 4,
        "evidence": 3,
    }
    assert compute_weighted_answer_score(ratings) == 71.0


def test_compute_weighted_answer_score_rejects_out_of_range() -> None:
    bad = {k: 6 for k in RUBRIC_WEIGHTS}
    with pytest.raises(ValueError):
        compute_weighted_answer_score(bad)


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (95.0, "Excellent"),
        (90.0, "Excellent"),
        (80.0, "Very good"),
        (75.0, "Very good"),
        (65.0, "Good"),
        (60.0, "Good"),
        (45.0, "Needs improvement"),
        (40.0, "Needs improvement"),
        (39.9, "More practice needed"),
        (0.0, "More practice needed"),
    ],
)
def test_interpret_score_bands(score: float, expected: str) -> None:
    assert interpret_score(score) == expected


def test_aggregate_report_scores_is_reproducible() -> None:
    q1 = InterviewQuestion(id="q1", session_id="s1", sequence_number=1, category="role_knowledge", question_text="Q1")
    q2 = InterviewQuestion(id="q2", session_id="s1", sequence_number=2, category="behavioural", question_text="Q2")
    a1 = InterviewAnswer(id="a1", session_id="s1", question_id="q1", answer_text="A1")
    a2 = InterviewAnswer(id="a2", session_id="s1", question_id="q2", answer_text="A2")

    eval1 = {"scores": {"relevance": 5, "role_knowledge": 5, "reasoning": 5, "clarity": 5, "evidence": 5}}
    eval2 = {"scores": {"relevance": 3, "role_knowledge": 3, "reasoning": 3, "clarity": 3, "evidence": 3}}

    overall, label, cats, dims = aggregate_report_scores([(q1, a1, eval1), (q2, a2, eval2)])
    assert float(overall) == 80.0
    assert label == "Very good"
    assert cats["role_knowledge"] == 100.0
    assert cats["behavioural"] == 60.0
    assert all(val == 80.0 for val in dims.values())
