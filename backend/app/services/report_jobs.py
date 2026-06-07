"""Rubric-aware session report assembly.

This service connects async report generation to the selected scenario, its
active rubric and dimensions, scenario goals, and target phrases. It produces
rubric-dimension scores with evidence snippets, goal completion statuses, and
target-phrase usage on top of the generic LLM/fallback report payload.

When a scenario has no active rubric (or no scenario is attached), the generic
dimension scores are preserved so report generation never fails.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import (
    ConversationTurn,
    Correction,
    Rubric,
    RubricDimension,
    Scenario,
    ScenarioPhrase,
)

GOAL_COMPLETED = "completed"
GOAL_PARTIAL = "partial"
GOAL_MISSED = "missed"

# A goal is "completed" once enough of its keywords appear in the learner's
# turns, "partial" when at least one keyword appears, and "missed" otherwise.
_PARTIAL_KEYWORD_RATIO = 0.5
_STOPWORDS = {"a", "an", "and", "the", "to", "of", "your", "you", "with", "for", "use", "ask", "about"}
_EVIDENCE_MAX_CHARS = 240


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower())


def _keywords(text: str) -> list[str]:
    return [token for token in _words(text) if len(token) > 2 and token not in _STOPWORDS]


def _normalize(text: str) -> str:
    """Lowercase, drop punctuation, and collapse whitespace for matching."""

    return " ".join(re.sub(r"[^a-z0-9']+", " ", text.lower()).split())


def _snippet(text: str) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= _EVIDENCE_MAX_CHARS:
        return cleaned
    return cleaned[: _EVIDENCE_MAX_CHARS - 1].rstrip() + "…"


@dataclass(frozen=True)
class ReportContext:
    """Scenario/rubric inputs collected for one practice session."""

    scenario: Scenario | None
    rubric: Rubric | None
    dimensions: list[RubricDimension]
    goals: list[str]
    phrases: list[ScenarioPhrase]
    user_turns: list[ConversationTurn]
    corrections: list[Correction]

    @property
    def has_rubric(self) -> bool:
        return self.rubric is not None and bool(self.dimensions)


async def load_report_context(db: AsyncSession, session_scenario_id: str | None, session_id: str, session_goals: list[str]) -> ReportContext:
    """Collect scenario, rubric, goals, phrases, and learner turns for scoring."""

    scenario: Scenario | None = None
    rubric: Rubric | None = None
    dimensions: list[RubricDimension] = []
    phrases: list[ScenarioPhrase] = []
    goals: list[str] = list(session_goals)

    if session_scenario_id:
        scenario = await db.get(Scenario, session_scenario_id)
        if scenario is not None and scenario.goals:
            # Scenario goals are the source of truth; merge any session goals.
            goals = list(dict.fromkeys([*scenario.goals, *session_goals]))
        rubric = (await db.execute(select(Rubric).where(Rubric.scenario_id == session_scenario_id, Rubric.is_active.is_(True)))).scalars().first()
        if rubric is not None:
            dimensions = list((await db.execute(select(RubricDimension).where(RubricDimension.rubric_id == rubric.id))).scalars().all())
        phrases = list((await db.execute(select(ScenarioPhrase).where(ScenarioPhrase.scenario_id == session_scenario_id))).scalars().all())

    user_turns = list(
        (await db.execute(select(ConversationTurn).where(ConversationTurn.session_id == session_id, ConversationTurn.speaker == "user").order_by(ConversationTurn.turn_index))).scalars().all()
    )
    corrections = list((await db.execute(select(Correction).where(Correction.session_id == session_id))).scalars().all())

    return ReportContext(
        scenario=scenario,
        rubric=rubric,
        dimensions=dimensions,
        goals=goals,
        phrases=phrases,
        user_turns=user_turns,
        corrections=corrections,
    )


def evaluate_goals(goals: list[str], user_turns: list[ConversationTurn]) -> list[dict[str, Any]]:
    """Classify each goal as completed/partial/missed with a turn snippet."""

    results: list[dict[str, Any]] = []
    for goal in goals:
        keywords = _keywords(goal)
        evidence = ""
        matched_keywords = 0
        if keywords:
            best_turn = ""
            best_hits = 0
            for turn in user_turns:
                turn_words = set(_words(turn.text))
                hits = sum(1 for keyword in keywords if keyword in turn_words)
                if hits > best_hits:
                    best_hits = hits
                    best_turn = turn.text
            matched_keywords = best_hits
            if best_hits:
                evidence = _snippet(best_turn)
        ratio = matched_keywords / len(keywords) if keywords else 0.0
        if ratio >= _PARTIAL_KEYWORD_RATIO and matched_keywords:
            status = GOAL_COMPLETED
        elif matched_keywords:
            status = GOAL_PARTIAL
        else:
            status = GOAL_MISSED
        results.append({"goal": goal, "status": status, "evidence": evidence})
    return results


def evaluate_target_phrases(phrases: list[ScenarioPhrase], user_turns: list[ConversationTurn]) -> list[dict[str, Any]]:
    """Detect whether each scenario target phrase was used by the learner."""

    spoken = [turn.text for turn in user_turns]
    spoken_normalized = [_normalize(text) for text in spoken]
    usage: list[dict[str, Any]] = []
    for phrase in phrases:
        needle = _normalize(phrase.text)
        used = False
        evidence = ""
        for original, normalized in zip(spoken, spoken_normalized, strict=False):
            if needle and needle in normalized:
                used = True
                evidence = _snippet(original)
                break
        usage.append(
            {
                "phrase": phrase.text,
                "translation": phrase.translation,
                "used": used,
                "evidence": evidence,
            }
        )
    return usage


def score_rubric_dimensions(dimensions: list[RubricDimension], generic_scores: dict[str, Any], corrections: list[Correction]) -> list[dict[str, Any]]:
    """Map rubric dimensions onto generic dimension scores with evidence.

    A dimension reuses the matching generic score when present; otherwise it
    falls back to the average generic score. Correction snippets provide
    evidence for grammar/expression-style dimensions.
    """

    numeric = [float(value) for value in generic_scores.values() if isinstance(value, int | float)]
    default_score = round(sum(numeric) / len(numeric), 1) if numeric else 75.0
    correction_evidence = "; ".join(_snippet(f"{c.original} → {c.corrected}") for c in corrections[:2] if c.corrected)

    scored: list[dict[str, Any]] = []
    for dimension in dimensions:
        key = dimension.name.lower()
        raw = generic_scores.get(key)
        score = float(raw) if isinstance(raw, int | float) else default_score
        evidence = correction_evidence if correction_evidence and key in {"grammar", "vocabulary", "accuracy", "expression"} else dimension.description
        scored.append(
            {
                "name": dimension.name,
                "weight": dimension.weight,
                "score": round(score, 1),
                "evidence": evidence,
            }
        )
    return scored


def weighted_overall(rubric_scores: list[dict[str, Any]], fallback: float) -> float:
    """Compute a weight-normalised overall score from rubric dimensions."""

    total_weight = sum(float(item.get("weight", 0)) for item in rubric_scores)
    if total_weight <= 0:
        return round(fallback, 1)
    weighted = sum(float(item["score"]) * float(item.get("weight", 0)) for item in rubric_scores)
    return round(weighted / total_weight, 1)


def assemble_report_fields(report_json: dict[str, Any], context: ReportContext) -> dict[str, Any]:
    """Build the rubric-aware fields layered on top of the generic payload.

    Returns a dict that can be spread into the ``SessionReport`` constructor.
    When no rubric is available the generic ``overall_score`` and
    ``dimension_scores`` are preserved untouched.
    """

    generic_scores = report_json.get("dimension_scores") or {}
    generic_overall = float(report_json.get("overall_score", 78))

    goal_completion = evaluate_goals(context.goals, context.user_turns)
    target_phrase_usage = evaluate_target_phrases(context.phrases, context.user_turns)
    recommended = _recommended_phrases(report_json, context, target_phrase_usage)

    fields: dict[str, Any] = {
        "overall_score": generic_overall,
        "dimension_scores": generic_scores,
        "rubric_id": context.rubric.id if context.rubric else None,
        "rubric_scores": [],
        "goal_completion": goal_completion,
        "target_phrase_usage": target_phrase_usage,
        "recommended_phrases": recommended,
    }

    if context.has_rubric:
        rubric_scores = score_rubric_dimensions(context.dimensions, generic_scores, context.corrections)
        fields["rubric_scores"] = rubric_scores
        fields["overall_score"] = weighted_overall(rubric_scores, generic_overall)
        # Surface rubric dimensions in dimension_scores so existing UI keeps working.
        fields["dimension_scores"] = {**generic_scores, **{item["name"].lower(): item["score"] for item in rubric_scores}}

    return fields


def _recommended_phrases(report_json: dict[str, Any], context: ReportContext, target_phrase_usage: list[dict[str, Any]]) -> list[str]:
    """Prefer unused scenario target phrases, then better-expression suggestions."""

    recommended: list[str] = [item["phrase"] for item in target_phrase_usage if not item["used"]]
    for correction in context.corrections:
        if correction.better_expression and correction.better_expression not in recommended:
            recommended.append(correction.better_expression)
    for phrase in report_json.get("recommended_phrases", []) or []:
        if isinstance(phrase, str) and phrase not in recommended:
            recommended.append(phrase)
    return recommended[:6] if recommended else list(report_json.get("recommended_phrases", []) or [])
