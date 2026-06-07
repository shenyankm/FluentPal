"""Adaptive learning recommendations derived from practice evidence.

This service turns completed practice into personalized next steps. It is fully
deterministic and requires no LLM provider, so local tests and no-provider demos
produce stable, explainable recommendations. New users receive useful onboarding
recommendations before any session exists.

Recommendation kinds:
- ``scenario``: a next scenario to practice.
- ``phrase_drill``: a phrase or expression to drill.
- ``review_task``: a review action over corrections, mistakes, or vocabulary.

Each recommendation carries a stable ``key``, a ``reason`` explaining why it was
surfaced, and a ``priority`` (lower sorts first) so ordering is reproducible.
"""

from collections import Counter
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import (
    Correction,
    MistakeItem,
    PracticeSession,
    RecommendationSnapshot,
    Scenario,
    ScenarioPhrase,
    SessionReport,
    User,
    UserProfile,
    VocabularyItem,
)

MAX_RECOMMENDATIONS = 6
LOW_MASTERY_THRESHOLD = 2


def _item(key: str, kind: str, title: str, reason: str, priority: int, **extra: Any) -> dict[str, Any]:
    return {"key": key, "kind": kind, "title": title, "reason": reason, "priority": priority, **extra}


def _onboarding_items(profile: UserProfile | None, scenarios: list[Scenario], phrases: list[ScenarioPhrase]) -> list[dict[str, Any]]:
    """Useful recommendations for a learner with no completed sessions yet."""
    goals = list(profile.goals) if profile and profile.goals else []
    target_level = profile.target_level if profile else "B1"

    items: list[dict[str, Any]] = []
    starter = _pick_scenario(scenarios, goals, target_level)
    if starter is not None:
        reason = f"Start with a {starter.level} scenario aligned to your goal of {goals[0]}." if goals else f"Start with a {starter.level} scenario to set your baseline."
        items.append(_item(f"scenario:{starter.id}", "scenario", starter.title, reason, 10, scenario_id=starter.id, scenario_slug=starter.slug))

    items.append(
        _item(
            "review_task:onboarding-baseline",
            "review_task",
            "Complete your first practice session",
            "Finish one session so recommendations can adapt to your real performance.",
            20,
            task_type="practice",
        )
    )

    if phrases:
        phrase = phrases[0]
        items.append(
            _item(
                f"phrase_drill:{phrase.id}",
                "phrase_drill",
                phrase.text,
                "Warm up with a high-frequency phrase before your first session.",
                30,
                phrase=phrase.text,
                usage_note=phrase.usage_note,
            )
        )
    return items[:MAX_RECOMMENDATIONS]


def _pick_scenario(scenarios: list[Scenario], goals: list[str], target_level: str) -> Scenario | None:
    if not scenarios:
        return None
    goal_text = " ".join(goals).lower()
    by_goal = [s for s in scenarios if any(g.lower() in (s.slug + " " + s.title).lower() for g in goals) or s.slug in goal_text]
    by_level = [s for s in scenarios if s.level == target_level]
    for candidate in (by_goal, by_level, scenarios):
        if candidate:
            return candidate[0]
    return None


def _evidence_items(
    profile: UserProfile | None,
    reports: list[SessionReport],
    corrections: list[Correction],
    mistakes: list[MistakeItem],
    vocabulary: list[VocabularyItem],
    scenarios: list[Scenario],
    phrases: list[ScenarioPhrase],
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    goals = list(profile.goals) if profile and profile.goals else []
    target_level = profile.target_level if profile else "B1"

    # 1. Weakest dimension from the most recent report drives a focused scenario.
    weak_dimension = _weakest_dimension(reports)
    scenario = _pick_scenario(scenarios, goals, target_level)
    if scenario is not None:
        reason = f"Your recent reports show '{weak_dimension}' as the lowest score, so keep practicing." if weak_dimension else "Keep building on your most recent practice."
        items.append(_item(f"scenario:{scenario.id}", "scenario", scenario.title, reason, 10, scenario_id=scenario.id, scenario_slug=scenario.slug))

    # 2. Most common correction error type becomes a review task.
    error_counts = Counter(c.error_type for c in corrections if c.error_type)
    if error_counts:
        error_type, count = error_counts.most_common(1)[0]
        items.append(
            _item(
                f"review_task:errors-{error_type}",
                "review_task",
                f"Review {error_type} corrections",
                f"You made {count} {error_type} correction(s) recently; review them to reduce repeats.",
                15,
                task_type="correction",
                error_type=error_type,
            )
        )

    # 3. Unresolved mistakes feed a review task.
    open_mistakes = [m for m in mistakes if m.status != "mastered"]
    if open_mistakes:
        items.append(
            _item(
                "review_task:open-mistakes",
                "review_task",
                "Clear your mistake notebook",
                f"You have {len(open_mistakes)} mistake(s) waiting for review.",
                25,
                task_type="mistake",
                count=len(open_mistakes),
            )
        )

    # 4. Low-mastery vocabulary becomes a phrase drill.
    weak_vocab = [v for v in vocabulary if v.mastery <= LOW_MASTERY_THRESHOLD]
    if weak_vocab:
        target = weak_vocab[0]
        items.append(
            _item(
                f"phrase_drill:{target.id}",
                "phrase_drill",
                target.phrase,
                f"Mastery is low ({target.mastery}/5); drill this phrase until it feels natural.",
                20,
                phrase=target.phrase,
                translation=target.translation,
            )
        )

    # 5. Recommended phrases from the latest report.
    recommended = _report_phrases(reports)
    for index, phrase_text in enumerate(recommended[:2]):
        items.append(
            _item(
                f"phrase_drill:report-{index}",
                "phrase_drill",
                phrase_text,
                "Suggested in your latest practice report.",
                35 + index,
                phrase=phrase_text,
            )
        )

    # 6. Fall back to a seeded scenario phrase if nothing else surfaced a drill.
    if not any(i["kind"] == "phrase_drill" for i in items) and phrases:
        phrase = phrases[0]
        items.append(
            _item(
                f"phrase_drill:{phrase.id}",
                "phrase_drill",
                phrase.text,
                "A useful phrase for your current scenarios.",
                40,
                phrase=phrase.text,
                usage_note=phrase.usage_note,
            )
        )

    items.sort(key=lambda i: i["priority"])
    return items[:MAX_RECOMMENDATIONS]


def _weakest_dimension(reports: list[SessionReport]) -> str | None:
    if not reports:
        return None
    scores = reports[0].dimension_scores or {}
    numeric = {name: float(value) for name, value in scores.items() if isinstance(value, int | float)}
    if not numeric:
        return None
    return str(min(numeric, key=lambda name: numeric[name]))


def _report_phrases(reports: list[SessionReport]) -> list[str]:
    phrases: list[str] = []
    for report in reports:
        for phrase in report.recommended_phrases or []:
            if phrase and phrase not in phrases:
                phrases.append(phrase)
    return phrases


def build_recommendations(
    *,
    profile: UserProfile | None,
    reports: list[SessionReport],
    corrections: list[Correction],
    mistakes: list[MistakeItem],
    vocabulary: list[VocabularyItem],
    scenarios: list[Scenario],
    phrases: list[ScenarioPhrase],
    completed_sessions: int,
) -> tuple[str, dict[str, int], list[dict[str, Any]]]:
    """Return ``(source, signals, items)`` for the given evidence.

    ``source`` is ``"onboarding"`` when no completed session exists yet and
    ``"evidence"`` once the learner has practice history to learn from.
    """
    signals = {
        "completed_sessions": completed_sessions,
        "reports": len(reports),
        "corrections": len(corrections),
        "mistakes": len(mistakes),
        "vocabulary": len(vocabulary),
    }
    if completed_sessions == 0:
        return "onboarding", signals, _onboarding_items(profile, scenarios, phrases)
    return "evidence", signals, _evidence_items(profile, reports, corrections, mistakes, vocabulary, scenarios, phrases)


async def generate_snapshot(db: AsyncSession, user: User) -> RecommendationSnapshot:
    """Build a recommendation snapshot from the user's current evidence.

    The previous snapshot for the user is replaced so the dashboard always reads
    a single stable, current snapshot.
    """
    profile = (await db.execute(select(UserProfile).where(UserProfile.user_id == user.id))).scalars().first()
    reports = list((await db.execute(select(SessionReport).where(SessionReport.user_id == user.id).order_by(SessionReport.created_at.desc()))).scalars().all())
    corrections = list((await db.execute(select(Correction).where(Correction.user_id == user.id))).scalars().all())
    mistakes = list((await db.execute(select(MistakeItem).where(MistakeItem.user_id == user.id))).scalars().all())
    vocabulary = list((await db.execute(select(VocabularyItem).where(VocabularyItem.user_id == user.id).order_by(VocabularyItem.mastery))).scalars().all())
    scenarios = list((await db.execute(select(Scenario).where(Scenario.is_active.is_(True)).order_by(Scenario.created_at))).scalars().all())
    phrases = list((await db.execute(select(ScenarioPhrase).order_by(ScenarioPhrase.created_at))).scalars().all())
    completed_sessions = len(list((await db.execute(select(PracticeSession.id).where(PracticeSession.user_id == user.id, PracticeSession.status == "ended"))).scalars().all()))

    source, signals, items = build_recommendations(
        profile=profile,
        reports=reports,
        corrections=corrections,
        mistakes=mistakes,
        vocabulary=vocabulary,
        scenarios=scenarios,
        phrases=phrases,
        completed_sessions=completed_sessions,
    )

    existing = (await db.execute(select(RecommendationSnapshot).where(RecommendationSnapshot.user_id == user.id))).scalars().all()
    for snapshot in existing:
        await db.delete(snapshot)
    snapshot = RecommendationSnapshot(user_id=user.id, source=source, signals=signals, items=items)
    db.add(snapshot)
    await db.flush()
    return snapshot
