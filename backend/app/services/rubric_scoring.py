"""Deterministic rubric-aware scoring for session reports (issue #22).

Report generation (``report_jobs``) produces generic dimension scores from the
language model. This module layers a *scenario-aware* evaluation on top: given
the selected scenario's active rubric, goals, and target phrases, it derives

* rubric-dimension scores weighted by the rubric and backed by evidence
  snippets taken from the transcript and corrections,
* goal completion statuses (``completed`` / ``partial`` / ``missed``) with the
  turns that support each judgement, and
* target-phrase usage detection (which scenario phrases the learner used).

The whole module is deterministic and provider-free: it works purely from data
already collected for the session, so it runs unchanged in tests and whenever no
AI key is configured. When a scenario has no active rubric the caller keeps the
existing generic dimensions, so report generation never fails for lack of a
rubric.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

# Status strings for a goal's completion judgement.
GOAL_COMPLETED = "completed"
GOAL_PARTIAL = "partial"
GOAL_MISSED = "missed"

# A learner turn must contain at least this many words to count as a substantive
# contribution toward a goal (filters out "yes"/"ok" style fillers).
_MIN_GOAL_TURN_WORDS = 4

# Score floor/ceiling applied to derived dimension scores so a single weak
# signal never collapses a dimension to zero or inflates it past 100.
_SCORE_MIN = 40.0
_SCORE_MAX = 96.0

# Severity weighting: each correction subtracts (severity * this) from the
# affected dimension's base score before clamping.
_CORRECTION_PENALTY = 6.0

# Map correction ``error_type`` values onto the rubric dimensions they affect.
_ERROR_TYPE_TO_DIMENSION = {
    "grammar": "grammar",
    "expression": "vocabulary",
    "vocabulary": "vocabulary",
    "fluency": "fluency",
    "pronunciation": "pronunciation",
}

_WORD_RE = re.compile(r"[a-z0-9']+")


def _tokens(text: str) -> list[str]:
    return _WORD_RE.findall(text.lower())


@dataclass
class RubricContext:
    """The scenario inputs needed to score a report against its rubric."""

    rubric_id: str | None
    rubric_title: str
    dimensions: list[dict[str, Any]] = field(default_factory=list)
    goals: list[str] = field(default_factory=list)
    target_phrases: list[dict[str, Any]] = field(default_factory=list)

    @property
    def has_rubric(self) -> bool:
        return bool(self.rubric_id) and bool(self.dimensions)


def _learner_turns(turns: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return only the learner's (user) turns, preserving order."""

    return [turn for turn in turns if turn.get("speaker") == "user"]


def _base_dimension_score(generic_scores: dict[str, Any], name: str) -> float:
    """Seed a dimension from the generic model score when available.

    Falls back to a neutral midpoint so a rubric dimension the generic scorer
    does not cover still produces a meaningful, evidence-adjusted number.
    """

    raw = generic_scores.get(name)
    if raw is None:
        return 72.0
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return 72.0
    return max(_SCORE_MIN, min(_SCORE_MAX, value))


def _evidence_for_dimension(name: str, corrections: list[dict[str, Any]]) -> tuple[float, list[str]]:
    """Return (penalty, evidence snippets) for a dimension from corrections."""

    penalty = 0.0
    evidence: list[str] = []
    for item in corrections:
        dimension = _ERROR_TYPE_TO_DIMENSION.get(str(item.get("error_type", "")))
        if dimension != name:
            continue
        try:
            severity = int(item.get("severity", 1))
        except (TypeError, ValueError):
            severity = 1
        penalty += max(1, severity) * _CORRECTION_PENALTY
        original = str(item.get("original", "")).strip()
        corrected = str(item.get("corrected", "")).strip()
        if original and corrected:
            evidence.append(f"{original} -> {corrected}")
    return penalty, evidence[:3]


def score_dimensions(
    context: RubricContext,
    generic_scores: dict[str, Any],
    corrections: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Produce rubric-dimension scores with weights and evidence snippets."""

    results: list[dict[str, Any]] = []
    for dimension in context.dimensions:
        name = str(dimension.get("name", "")).strip()
        if not name:
            continue
        try:
            weight = float(dimension.get("weight", 0.0))
        except (TypeError, ValueError):
            weight = 0.0
        base = _base_dimension_score(generic_scores, name)
        penalty, evidence = _evidence_for_dimension(name, corrections)
        score = max(_SCORE_MIN, min(_SCORE_MAX, base - penalty))
        results.append(
            {
                "name": name,
                "weight": round(weight, 4),
                "score": round(score, 1),
                "description": str(dimension.get("description", "")),
                "evidence": evidence,
            }
        )
    return results


def weighted_overall(dimension_scores: list[dict[str, Any]]) -> float | None:
    """Return the weight-normalized overall score, or ``None`` when unweighted."""

    total_weight = sum(float(item.get("weight", 0.0)) for item in dimension_scores)
    if total_weight <= 0:
        return None
    weighted = sum(float(item.get("score", 0.0)) * float(item.get("weight", 0.0)) for item in dimension_scores)
    return round(weighted / total_weight, 1)


def _goal_keywords(goal: str) -> set[str]:
    """Extract the content keywords from a goal phrase (drops stopwords)."""

    stop = {
        "a",
        "an",
        "and",
        "are",
        "ask",
        "be",
        "can",
        "for",
        "in",
        "of",
        "on",
        "or",
        "the",
        "to",
        "use",
        "using",
        "with",
        "your",
    }
    return {token for token in _tokens(goal) if token not in stop and len(token) > 2}


def evaluate_goals(goals: list[str], turns: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Judge each goal as completed / partial / missed with supporting evidence.

    Heuristic and deterministic: a goal is ``completed`` when the learner's turns
    contain most of its content keywords, ``partial`` when at least one keyword
    appears in a substantive turn, and ``missed`` otherwise. Evidence is the
    learner turns that matched, so the report can show *why* a goal was credited.
    """

    learner_turns = _learner_turns(turns)
    results: list[dict[str, Any]] = []
    for goal in goals:
        keywords = _goal_keywords(goal)
        matched_turns: list[str] = []
        matched_keywords: set[str] = set()
        for turn in learner_turns:
            text = str(turn.get("text", ""))
            turn_tokens = set(_tokens(text))
            hit = keywords & turn_tokens
            if hit and len(turn_tokens) >= _MIN_GOAL_TURN_WORDS:
                matched_keywords |= hit
                matched_turns.append(text)
        if not keywords:
            status = GOAL_MISSED
        elif len(matched_keywords) >= max(1, len(keywords) - 1):
            status = GOAL_COMPLETED
        elif matched_keywords:
            status = GOAL_PARTIAL
        else:
            status = GOAL_MISSED
        results.append(
            {
                "goal": goal,
                "status": status,
                "evidence": matched_turns[:2],
            }
        )
    return results


def detect_phrase_usage(target_phrases: list[dict[str, Any]], turns: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Detect which scenario target phrases the learner actually used.

    A phrase counts as used when a learner turn contains all of its content
    tokens (order-independent), tolerating punctuation and casing differences.
    The matching turn is returned as evidence.
    """

    learner_turns = _learner_turns(turns)
    results: list[dict[str, Any]] = []
    for phrase in target_phrases:
        text = str(phrase.get("text", "")).strip()
        if not text:
            continue
        phrase_tokens = set(_tokens(text))
        if not phrase_tokens:
            continue
        used = False
        evidence = ""
        for turn in learner_turns:
            turn_tokens = set(_tokens(str(turn.get("text", ""))))
            if phrase_tokens.issubset(turn_tokens):
                used = True
                evidence = str(turn.get("text", ""))
                break
        results.append(
            {
                "text": text,
                "translation": str(phrase.get("translation", "")),
                "used": used,
                "evidence": evidence,
            }
        )
    return results


def build_rubric_evaluation(
    context: RubricContext,
    generic_scores: dict[str, Any],
    turns: list[dict[str, Any]],
    corrections: list[dict[str, Any]],
) -> dict[str, Any]:
    """Assemble the full rubric-aware evaluation payload for a report.

    Returns a dict with ``rubric_id``, ``rubric_dimension_scores``,
    ``goal_completions``, ``phrase_usage``, and a weight-normalized
    ``overall_score`` (``None`` when the rubric carries no usable weights).
    """

    dimension_scores = score_dimensions(context, generic_scores, corrections)
    return {
        "rubric_id": context.rubric_id,
        "rubric_title": context.rubric_title,
        "rubric_dimension_scores": dimension_scores,
        "overall_score": weighted_overall(dimension_scores),
        "goal_completions": evaluate_goals(context.goals, turns),
        "phrase_usage": detect_phrase_usage(context.target_phrases, turns),
    }
