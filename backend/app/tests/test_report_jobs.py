"""Unit tests for rubric-aware report assembly (no provider, deterministic)."""

from backend.app.db.models import ConversationTurn, Correction, Rubric, RubricDimension, Scenario, ScenarioPhrase
from backend.app.services.report_jobs import (
    GOAL_COMPLETED,
    GOAL_MISSED,
    GOAL_PARTIAL,
    ReportContext,
    assemble_report_fields,
    evaluate_goals,
    evaluate_target_phrases,
    score_rubric_dimensions,
    weighted_overall,
)


def _turn(text: str, index: int = 0) -> ConversationTurn:
    return ConversationTurn(session_id="s1", turn_index=index, speaker="user", text=text)


def _generic_report() -> dict:
    return {
        "overall_score": 78,
        "cefr_estimate": "B1",
        "dimension_scores": {"pronunciation": 70, "fluency": 80, "grammar": 60, "vocabulary": 90, "interaction": 88},
        "recommended_phrases": ["Generic phrase."],
    }


def test_evaluate_goals_classifies_completed_partial_missed() -> None:
    # Arrange
    goals = ["use STAR structure", "ask clarifying questions"]
    turns = [_turn("I will describe the situation, task, action and result using STAR structure.", 0)]

    # Act
    results = evaluate_goals(goals, turns)

    # Assert
    assert results[0]["status"] == GOAL_COMPLETED
    assert results[0]["evidence"]
    assert results[1]["status"] == GOAL_MISSED


def test_evaluate_goals_marks_partial_when_some_keywords_present() -> None:
    goals = ["summarize progress and blockers clearly"]
    turns = [_turn("Let me summarize what happened.", 0)]

    results = evaluate_goals(goals, turns)

    assert results[0]["status"] in {GOAL_PARTIAL, GOAL_COMPLETED}
    assert results[0]["status"] == GOAL_PARTIAL


def test_evaluate_target_phrases_detects_usage() -> None:
    phrases = [
        ScenarioPhrase(scenario_id="sc1", text="Let me give you a concrete example.", translation="zh"),
        ScenarioPhrase(scenario_id="sc1", text="Could you clarify that?", translation="zh"),
    ]
    turns = [_turn("Sure, let me give you a concrete example of my work.", 0)]

    usage = evaluate_target_phrases(phrases, turns)

    assert usage[0]["used"] is True
    assert usage[0]["evidence"]
    assert usage[1]["used"] is False


def test_score_rubric_dimensions_reuses_generic_and_falls_back() -> None:
    dimensions = [
        RubricDimension(rubric_id="r1", name="grammar", weight=0.5, description="Grammar accuracy"),
        RubricDimension(rubric_id="r1", name="empathy", weight=0.5, description="Shows empathy"),
    ]
    corrections = [Correction(user_id="u", session_id="s", error_type="grammar", original="I want improve", corrected="I want to improve")]

    scored = score_rubric_dimensions(dimensions, {"grammar": 60, "fluency": 80}, corrections)

    grammar = next(item for item in scored if item["name"] == "grammar")
    empathy = next(item for item in scored if item["name"] == "empathy")
    assert grammar["score"] == 60  # reused generic score
    assert "→" in grammar["evidence"]  # correction evidence
    assert empathy["score"] == 70  # average fallback of generic scores


def test_weighted_overall_normalises_by_weight() -> None:
    scores = [{"score": 60, "weight": 0.5}, {"score": 80, "weight": 0.5}]
    assert weighted_overall(scores, fallback=99) == 70.0
    assert weighted_overall([], fallback=42.4) == 42.4


def test_assemble_report_fields_with_rubric() -> None:
    scenario = Scenario(slug="x", title="X", description="d", goals=["use STAR structure"])
    rubric = Rubric(scenario_id="sc1", title="R")
    rubric.id = "rub1"
    dimensions = [RubricDimension(rubric_id="rub1", name="grammar", weight=1.0, description="Grammar")]
    context = ReportContext(
        scenario=scenario,
        rubric=rubric,
        dimensions=dimensions,
        goals=["use STAR structure"],
        phrases=[ScenarioPhrase(scenario_id="sc1", text="Let me give you a concrete example.", translation="zh")],
        user_turns=[_turn("I used STAR structure to answer.", 0)],
        corrections=[],
    )

    fields = assemble_report_fields(_generic_report(), context)

    assert fields["rubric_id"] == "rub1"
    assert fields["rubric_scores"]
    assert fields["goal_completion"][0]["status"] == GOAL_COMPLETED
    assert fields["overall_score"] == 60.0  # single grammar dimension weight 1.0
    # Unused target phrase is recommended.
    assert "Let me give you a concrete example." in fields["recommended_phrases"]


def test_assemble_report_fields_without_rubric_preserves_generic() -> None:
    context = ReportContext(
        scenario=None,
        rubric=None,
        dimensions=[],
        goals=[],
        phrases=[],
        user_turns=[_turn("Hello there.", 0)],
        corrections=[],
    )

    fields = assemble_report_fields(_generic_report(), context)

    assert fields["rubric_id"] is None
    assert fields["rubric_scores"] == []
    assert fields["overall_score"] == 78  # generic preserved
    assert fields["dimension_scores"] == _generic_report()["dimension_scores"]
    assert fields["recommended_phrases"] == ["Generic phrase."]
