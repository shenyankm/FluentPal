"""Adaptive learning recommendations derived from practice evidence.

This service turns completed-practice evidence into personalized, explainable
next steps for a learner (issue #21). It is fully deterministic: given the same
evidence it always produces the same recommendations, so it needs no model
provider and behaves identically in local tests and no-provider demos.

Evidence considered
--------------------
* Session reports (weaknesses, recommended phrases, next actions, scores)
* Corrections and saved mistake items (recurring error categories)
* Vocabulary items still being learned (low mastery)
* Daily tasks that remain pending
* The user's profile goals and target level (and per-session learning goals)

Output shape
------------
A :class:`Recommendation` bundle with three lists, each carrying a human
``reason`` so the dashboard can explain *why* a step is suggested:

* ``scenarios``     - next scenarios to practice
* ``phrase_drills`` - phrases/expressions to drill
* ``review_tasks``  - corrections/vocabulary/tasks to review

Three generation paths are supported, mirroring the acceptance criteria:

* ``onboarding`` - a brand-new user with no sessions still gets useful starter
  recommendations seeded from their goals and the active scenario catalog.
* ``evidence``   - a user with completed sessions gets recommendations grounded
  in their reports, corrections, vocabulary, and goals.
* ``fallback``   - when neither evidence nor a scenario catalog is available
  (e.g. an empty/no-provider demo database) a deterministic static default is
  returned so the surface is never empty.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import (
    Correction,
    DailyTask,
    MistakeItem,
    PracticeSession,
    RecommendationSnapshot,
    Scenario,
    SessionReport,
    User,
    UserProfile,
    VocabularyItem,
)

# How many items of each kind to surface. Kept small so the dashboard shows a
# focused, stable set of next steps rather than an overwhelming backlog.
MAX_SCENARIOS = 3
MAX_PHRASE_DRILLS = 4
MAX_REVIEW_TASKS = 5

SOURCE_EVIDENCE = "evidence"
SOURCE_ONBOARDING = "onboarding"
SOURCE_FALLBACK = "fallback"

# Deterministic default headline used when there is neither evidence nor a
# scenario catalog (an empty or no-provider database). Never provider-dependent.
FALLBACK_HEADLINE = "Start with a short guided speaking session."


@dataclass(frozen=True)
class RecommendedScenario:
    scenario_id: str | None
    slug: str
    title: str
    level: str
    reason: str


@dataclass(frozen=True)
class PhraseDrill:
    phrase: str
    reason: str


@dataclass(frozen=True)
class ReviewSuggestion:
    kind: str
    title: str
    reason: str


@dataclass(frozen=True)
class Recommendation:
    source: str
    headline: str
    evidence_signature: str
    scenarios: list[RecommendedScenario] = field(default_factory=list)
    phrase_drills: list[PhraseDrill] = field(default_factory=list)
    review_tasks: list[ReviewSuggestion] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return {
            "source": self.source,
            "headline": self.headline,
            "evidence_signature": self.evidence_signature,
            "scenarios": [asdict(item) for item in self.scenarios],
            "phrase_drills": [asdict(item) for item in self.phrase_drills],
            "review_tasks": [asdict(item) for item in self.review_tasks],
        }


@dataclass
class _Evidence:
    goals: list[str]
    target_level: str
    session_count: int
    reports: list[SessionReport]
    corrections: list[Correction]
    mistakes: list[MistakeItem]
    vocabulary: list[VocabularyItem]
    pending_tasks: list[DailyTask]
    scenarios: list[Scenario]


def _signature(evidence: _Evidence) -> str:
    """A stable fingerprint of the inputs that change the recommendation.

    Used to decide whether a persisted snapshot is still current. Only the
    counts and identifiers that affect the output are hashed, so cosmetic
    timestamp churn does not force needless regeneration.
    """

    payload = {
        "goals": sorted(evidence.goals),
        "level": evidence.target_level,
        "sessions": evidence.session_count,
        "reports": sorted(report.id for report in evidence.reports),
        "corrections": sorted(item.id for item in evidence.corrections),
        "mistakes": sorted(item.id for item in evidence.mistakes),
        "vocabulary": sorted(item.id for item in evidence.vocabulary),
        "tasks": sorted(item.id for item in evidence.pending_tasks),
        "scenarios": sorted(item.id for item in evidence.scenarios),
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:64]


async def _load_evidence(db: AsyncSession, user: User) -> _Evidence:
    profile = (await db.execute(select(UserProfile).where(UserProfile.user_id == user.id))).scalars().first()
    goals = list(profile.goals) if profile and profile.goals else []
    target_level = profile.target_level if profile and profile.target_level else "B1"

    session_count = int(await db.scalar(select(func.count()).select_from(PracticeSession).where(PracticeSession.user_id == user.id)) or 0)

    reports = list(
        (await db.execute(select(SessionReport).where(SessionReport.user_id == user.id, SessionReport.status == "ready").order_by(SessionReport.created_at.desc()).limit(5))).scalars().all()
    )
    corrections = list((await db.execute(select(Correction).where(Correction.user_id == user.id).order_by(Correction.created_at.desc()).limit(50))).scalars().all())
    mistakes = list((await db.execute(select(MistakeItem).where(MistakeItem.user_id == user.id, MistakeItem.status != "mastered").order_by(MistakeItem.created_at.desc()).limit(50))).scalars().all())
    vocabulary = list(
        (await db.execute(select(VocabularyItem).where(VocabularyItem.user_id == user.id, VocabularyItem.mastery < 3).order_by(VocabularyItem.mastery, VocabularyItem.created_at.desc()).limit(20)))
        .scalars()
        .all()
    )
    pending_tasks = list((await db.execute(select(DailyTask).where(DailyTask.user_id == user.id, DailyTask.status == "pending").order_by(DailyTask.created_at.desc()).limit(20))).scalars().all())
    scenarios = list((await db.execute(select(Scenario).where(Scenario.is_active.is_(True)).order_by(Scenario.created_at))).scalars().all())

    return _Evidence(
        goals=goals,
        target_level=target_level,
        session_count=session_count,
        reports=reports,
        corrections=corrections,
        mistakes=mistakes,
        vocabulary=vocabulary,
        pending_tasks=pending_tasks,
        scenarios=scenarios,
    )


def _top_error_categories(evidence: _Evidence) -> list[str]:
    """Rank recurring error categories from corrections and saved mistakes."""

    counts: dict[str, int] = {}
    for correction in evidence.corrections:
        if correction.error_type:
            counts[correction.error_type] = counts.get(correction.error_type, 0) + max(1, correction.severity)
    for mistake in evidence.mistakes:
        if mistake.category:
            counts[mistake.category] = counts.get(mistake.category, 0) + 1
    return [category for category, _ in sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))]


def _scenario_matches_goal(scenario: Scenario, goal: str) -> bool:
    needle = goal.strip().lower()
    if not needle:
        return False
    haystack = " ".join([scenario.slug, scenario.title, scenario.description, " ".join(scenario.goals or [])]).lower()
    return needle in haystack


def _recommend_scenarios(evidence: _Evidence) -> list[RecommendedScenario]:
    if not evidence.scenarios:
        return []

    chosen: list[RecommendedScenario] = []
    used: set[str] = set()

    # 1) Scenarios aligned with the learner's stated goals.
    for goal in evidence.goals:
        for scenario in evidence.scenarios:
            if scenario.id in used:
                continue
            if _scenario_matches_goal(scenario, goal):
                chosen.append(
                    RecommendedScenario(
                        scenario_id=scenario.id,
                        slug=scenario.slug,
                        title=scenario.title,
                        level=scenario.level,
                        reason=f"Matches your goal: {goal}.",
                    )
                )
                used.add(scenario.id)
                break
        if len(chosen) >= MAX_SCENARIOS:
            return chosen[:MAX_SCENARIOS]

    # 2) Scenarios at the learner's target level to keep difficulty appropriate.
    for scenario in evidence.scenarios:
        if len(chosen) >= MAX_SCENARIOS:
            break
        if scenario.id in used:
            continue
        if scenario.level == evidence.target_level:
            chosen.append(
                RecommendedScenario(
                    scenario_id=scenario.id,
                    slug=scenario.slug,
                    title=scenario.title,
                    level=scenario.level,
                    reason=f"Matched to your target level {evidence.target_level}.",
                )
            )
            used.add(scenario.id)

    # 3) Fill remaining slots with any active scenario for breadth.
    for scenario in evidence.scenarios:
        if len(chosen) >= MAX_SCENARIOS:
            break
        if scenario.id in used:
            continue
        chosen.append(
            RecommendedScenario(
                scenario_id=scenario.id,
                slug=scenario.slug,
                title=scenario.title,
                level=scenario.level,
                reason="A fresh scenario to broaden your speaking practice.",
            )
        )
        used.add(scenario.id)

    return chosen[:MAX_SCENARIOS]


def _recommend_phrase_drills(evidence: _Evidence) -> list[PhraseDrill]:
    drills: list[PhraseDrill] = []
    seen: set[str] = set()

    def _add(phrase: str, reason: str) -> None:
        key = phrase.strip().lower()
        if not key or key in seen:
            return
        seen.add(key)
        drills.append(PhraseDrill(phrase=phrase.strip(), reason=reason))

    # Phrases the latest reports already recommended carry the strongest signal.
    for report in evidence.reports:
        for phrase in report.recommended_phrases or []:
            _add(str(phrase), "Recommended by your latest practice report.")
            if len(drills) >= MAX_PHRASE_DRILLS:
                return drills

    # Corrections suggest better expressions to drill directly.
    for correction in evidence.corrections:
        better = (correction.better_expression or correction.corrected or "").strip()
        if better:
            _add(better, f"A stronger way to express a {correction.error_type or 'recurring'} point you missed.")
            if len(drills) >= MAX_PHRASE_DRILLS:
                return drills

    # Vocabulary still being learned rounds out the drill set.
    for item in evidence.vocabulary:
        phrase = (item.phrase or "").strip()
        if phrase:
            _add(phrase, "A saved phrase you are still mastering.")
            if len(drills) >= MAX_PHRASE_DRILLS:
                return drills

    return drills


def _recommend_review_tasks(evidence: _Evidence) -> list[ReviewSuggestion]:
    tasks: list[ReviewSuggestion] = []

    # Recurring error categories are the highest-value review focus.
    for category in _top_error_categories(evidence):
        tasks.append(
            ReviewSuggestion(
                kind="error_category",
                title=f"Review your recurring {category} mistakes.",
                reason="This error type appears repeatedly across your sessions.",
            )
        )
        if len(tasks) >= MAX_REVIEW_TASKS:
            return tasks

    # Concrete corrected sentences to re-practice.
    for mistake in evidence.mistakes:
        target = (mistake.corrected or mistake.original or "").strip()
        if target:
            tasks.append(
                ReviewSuggestion(
                    kind="mistake",
                    title=f"Re-practice: {target}",
                    reason="A saved correction that is not yet marked mastered.",
                )
            )
            if len(tasks) >= MAX_REVIEW_TASKS:
                return tasks

    # Weaknesses called out by reports.
    for report in evidence.reports:
        for weakness in report.weaknesses or []:
            tasks.append(
                ReviewSuggestion(
                    kind="weakness",
                    title=f"Work on: {weakness}",
                    reason="Flagged as a weakness in a recent report.",
                )
            )
            if len(tasks) >= MAX_REVIEW_TASKS:
                return tasks

    # Pending daily tasks keep the learner's routine moving.
    for task in evidence.pending_tasks:
        tasks.append(
            ReviewSuggestion(
                kind="daily_task",
                title=task.title,
                reason="A pending daily task on your plan.",
            )
        )
        if len(tasks) >= MAX_REVIEW_TASKS:
            return tasks

    return tasks


def _onboarding_recommendation(evidence: _Evidence) -> Recommendation:
    """Useful starter recommendations for a user with no completed sessions."""

    scenarios = _recommend_scenarios(evidence)
    if not scenarios:
        return _fallback_recommendation(_signature(evidence))

    headline = f"Begin your first session toward: {evidence.goals[0]}." if evidence.goals else "Begin your first guided speaking session."

    phrase_drills = [
        PhraseDrill(phrase="Let me give you a concrete example.", reason="A versatile phrase to structure spoken answers."),
        PhraseDrill(phrase="Could you clarify what you mean by that?", reason="Keeps a conversation flowing when you need detail."),
    ]
    review_tasks = [
        ReviewSuggestion(kind="onboarding", title="Set a daily speaking goal.", reason="A routine makes early progress measurable."),
    ]
    for task in evidence.pending_tasks[:2]:
        review_tasks.append(ReviewSuggestion(kind="daily_task", title=task.title, reason="A pending task already on your plan."))

    return Recommendation(
        source=SOURCE_ONBOARDING,
        headline=headline,
        evidence_signature=_signature(evidence),
        scenarios=scenarios,
        phrase_drills=phrase_drills[:MAX_PHRASE_DRILLS],
        review_tasks=review_tasks[:MAX_REVIEW_TASKS],
    )


def _evidence_recommendation(evidence: _Evidence) -> Recommendation:
    scenarios = _recommend_scenarios(evidence)
    phrase_drills = _recommend_phrase_drills(evidence)
    review_tasks = _recommend_review_tasks(evidence)

    categories = _top_error_categories(evidence)
    if categories:
        headline = f"Focus next on your recurring {categories[0]} mistakes."
    elif evidence.goals:
        headline = f"Keep building toward: {evidence.goals[0]}."
    else:
        headline = "Keep your speaking streak going with a focused session."

    return Recommendation(
        source=SOURCE_EVIDENCE,
        headline=headline,
        evidence_signature=_signature(evidence),
        scenarios=scenarios,
        phrase_drills=phrase_drills,
        review_tasks=review_tasks,
    )


def _fallback_recommendation(signature: str) -> Recommendation:
    """Deterministic default used when there is no evidence and no catalog."""

    return Recommendation(
        source=SOURCE_FALLBACK,
        headline=FALLBACK_HEADLINE,
        evidence_signature=signature,
        scenarios=[
            RecommendedScenario(
                scenario_id=None,
                slug="behavioral-interview",
                title="Behavioral Interview",
                level="B1",
                reason="A versatile starting scenario to build core speaking confidence.",
            ),
        ],
        phrase_drills=[
            PhraseDrill(phrase="Let me give you a concrete example.", reason="A reliable phrase for structuring spoken answers."),
            PhraseDrill(phrase="Could you clarify what you mean by that?", reason="Keeps a conversation going when you need more detail."),
        ],
        review_tasks=[
            ReviewSuggestion(kind="warmup", title="Warm up by reading three sentences aloud.", reason="Primes pronunciation and fluency before your first session."),
        ],
    )


def build_recommendation(evidence: _Evidence) -> Recommendation:
    """Pure (evidence -> recommendation) function, easy to unit test."""

    signature = _signature(evidence)
    if evidence.session_count == 0 and not evidence.reports:
        if not evidence.scenarios:
            return _fallback_recommendation(signature)
        return _onboarding_recommendation(evidence)
    return _evidence_recommendation(evidence)


async def generate_recommendation(db: AsyncSession, user: User) -> Recommendation:
    """Load a user's evidence and derive a fresh recommendation bundle."""

    evidence = await _load_evidence(db, user)
    return build_recommendation(evidence)


def _snapshot_to_dict(snapshot: RecommendationSnapshot) -> dict[str, object]:
    return {
        "source": snapshot.source,
        "headline": snapshot.headline,
        "evidence_signature": snapshot.evidence_signature,
        "scenarios": snapshot.scenarios,
        "phrase_drills": snapshot.phrase_drills,
        "review_tasks": snapshot.review_tasks,
    }


async def get_or_refresh_snapshot(db: AsyncSession, user: User) -> dict[str, object]:
    """Return a stable, persisted recommendation snapshot for ``user``.

    The latest snapshot is reused while the underlying evidence is unchanged so
    the dashboard shows a stable set of next steps. When the evidence signature
    changes (a new report, correction, mastered item, etc.) a fresh snapshot is
    persisted and returned. The newly generated recommendation is always
    committed before returning so repeated calls converge on one snapshot.
    """

    recommendation = await generate_recommendation(db, user)

    latest = (await db.execute(select(RecommendationSnapshot).where(RecommendationSnapshot.user_id == user.id).order_by(RecommendationSnapshot.created_at.desc()).limit(1))).scalars().first()

    if latest is not None and latest.evidence_signature == recommendation.evidence_signature:
        return _snapshot_to_dict(latest)

    payload = recommendation.to_dict()
    snapshot = RecommendationSnapshot(
        user_id=user.id,
        source=recommendation.source,
        evidence_signature=recommendation.evidence_signature,
        headline=recommendation.headline,
        scenarios=payload["scenarios"],
        phrase_drills=payload["phrase_drills"],
        review_tasks=payload["review_tasks"],
    )
    db.add(snapshot)
    await db.commit()
    await db.refresh(snapshot)
    return _snapshot_to_dict(snapshot)
