"""Unit tests for the deterministic rubric-scoring service (issue #22)."""

from backend.app.services.rubric_scoring import (
    GOAL_COMPLETED,
    GOAL_MISSED,
    GOAL_PARTIAL,
    RubricContext,
    build_rubric_evaluation,
    detect_phrase_usage,
    evaluate_goals,
    score_dimensions,
    weighted_overall,
)


def _context() -> RubricContext:
    return RubricContext(
        rubric_id="rub-1",
        rubric_title="Interview Rubric",
        dimensions=[
            {"name": "grammar", "weight": 0.5, "description": "Accurate grammar"},
            {"name": "fluency", "weight": 0.5, "description": "Smooth delivery"},
        ],
        goals=["use STAR structure", "answer behavioral questions"],
        target_phrases=[
            {"text": "Let me give you a concrete example.", "translation": "让我举个例子。"},
            {"text": "Could you clarify that?", "translation": "你能澄清吗？"},
        ],
    )


def test_score_dimensions_applies_correction_penalty_with_evidence() -> None:
    context = _context()
    generic = {"grammar": 90, "fluency": 80}
    corrections = [
        {"error_type": "grammar", "severity": 2, "original": "I goes", "corrected": "I go"},
    ]

    scores = score_dimensions(context, generic, corrections)

    by_name = {item["name"]: item for item in scores}
    # Grammar takes a 2*6=12 penalty from the severity-2 correction.
    assert by_name["grammar"]["score"] == 78.0
    assert by_name["grammar"]["evidence"] == ["I goes -> I go"]
    # Fluency has no matching corrections, so it keeps its base score.
    assert by_name["fluency"]["score"] == 80.0
    assert by_name["fluency"]["evidence"] == []


def test_weighted_overall_normalizes_by_weight() -> None:
    scores = [
        {"name": "grammar", "weight": 0.5, "score": 80.0},
        {"name": "fluency", "weight": 0.5, "score": 60.0},
    ]
    assert weighted_overall(scores) == 70.0


def test_weighted_overall_returns_none_without_weights() -> None:
    scores = [{"name": "grammar", "weight": 0.0, "score": 80.0}]
    assert weighted_overall(scores) is None


def test_evaluate_goals_marks_completed_partial_and_missed() -> None:
    goals = ["use STAR structure", "describe project budget timeline tradeoffs", "discuss compliance constraints"]
    turns = [
        {"speaker": "ai", "text": "Tell me about a challenge."},
        {"speaker": "user", "text": "I used the STAR structure to explain the situation and result."},
        {"speaker": "user", "text": "I described the project budget at a high level."},
    ]

    results = evaluate_goals(goals, turns)
    by_goal = {item["goal"]: item for item in results}

    # Both keywords (structure) present -> completed (2 keywords, need >=1).
    assert by_goal["use STAR structure"]["status"] == GOAL_COMPLETED
    assert by_goal["use STAR structure"]["evidence"]
    # 4 keywords (project, budget, timeline, tradeoffs); only project+budget hit
    # -> 2 of 4 keywords matched, which is partial (needs >=3 for completed).
    assert by_goal["describe project budget timeline tradeoffs"]["status"] == GOAL_PARTIAL
    assert by_goal["discuss compliance constraints"]["status"] == GOAL_MISSED
    assert by_goal["discuss compliance constraints"]["evidence"] == []


def test_detect_phrase_usage_flags_used_and_unused() -> None:
    phrases = [
        {"text": "Let me give you a concrete example.", "translation": ""},
        {"text": "Could you clarify that?", "translation": ""},
    ]
    turns = [
        {"speaker": "user", "text": "Sure, let me give you a concrete example from last year."},
        {"speaker": "ai", "text": "Could you clarify that?"},  # AI turn must not count.
    ]

    results = detect_phrase_usage(phrases, turns)
    by_text = {item["text"]: item for item in results}

    assert by_text["Let me give you a concrete example."]["used"] is True
    assert by_text["Let me give you a concrete example."]["evidence"]
    # The phrase only appears in an AI turn, so it is not credited to the learner.
    assert by_text["Could you clarify that?"]["used"] is False


def test_build_rubric_evaluation_assembles_full_payload() -> None:
    context = _context()
    turns = [
        {"speaker": "user", "text": "I used the STAR structure to answer behavioral questions clearly."},
    ]
    payload = build_rubric_evaluation(
        context,
        generic_scores={"grammar": 88, "fluency": 80},
        turns=turns,
        corrections=[],
    )

    assert payload["rubric_id"] == "rub-1"
    assert payload["overall_score"] == 84.0  # (88 + 80) / 2 with equal weights
    assert len(payload["rubric_dimension_scores"]) == 2
    assert len(payload["goal_completions"]) == 2
    assert len(payload["phrase_usage"]) == 2


def test_context_without_dimensions_is_not_usable() -> None:
    context = RubricContext(rubric_id="rub-1", rubric_title="t", dimensions=[])
    assert context.has_rubric is False
