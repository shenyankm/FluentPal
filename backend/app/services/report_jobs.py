"""Asynchronous session-report analysis jobs.

Report generation aggregates long-running work (transcription, scoring,
correction aggregation, report synthesis) that must not block the request or
WebSocket close path. When a session ends we create a ``pending`` report row
and enqueue an analysis job. A worker later runs the job and updates the same
row to ``ready`` or ``failed``.

Two execution paths are supported:

* Redis-backed queue: when ``REDIS_URL`` is set and ``REPORT_WORKER_ENABLED`` is
  true, the job id is pushed onto a Redis list and a separate worker process
  (``python -m backend.app.services.report_jobs``) pops and runs it.
* Local fallback: when no worker is configured, the job runs in-process right
  after enqueue so single-node and test environments still produce a report.

Jobs are idempotent: a job operates on the report row keyed by ``session_id``
and never creates a duplicate, so a retry after a failure updates the existing
record instead of inserting a new one.
"""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass
from importlib import import_module
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai.bailian import REPORT_SYSTEM_PROMPT, BailianClient
from backend.app.core.config import Settings, get_settings
from backend.app.db.models import (
    AudioAsset,
    ConversationTurn,
    Correction,
    ModelCallLog,
    PracticeSession,
    PronunciationAssessment,
    Rubric,
    RubricDimension,
    Scenario,
    ScenarioPhrase,
    SessionReport,
    TranscriptSegment,
    VocabularyItem,
)
from backend.app.db.session import AsyncSessionLocal

logger = logging.getLogger("backend.app.services.report_jobs")

STATUS_PENDING = "pending"
STATUS_READY = "ready"
STATUS_FAILED = "failed"
GOAL_COMPLETED = "completed"
GOAL_PARTIAL = "partial"
GOAL_MISSED = "missed"

# Marker recorded on the report when a configured queue is unreachable and the
# job falls back to in-process generation, so operators can audit the outage.
DEGRADED_ENQUEUE_NOTE = "degraded: queue unreachable, ran report locally"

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
    return cleaned[: _EVIDENCE_MAX_CHARS - 1].rstrip() + "..."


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


def _redis_enabled(settings: Settings) -> bool:
    return bool(settings.redis_url) and settings.report_worker_enabled


def _redis_client(settings: Settings) -> Any:
    redis: Any = import_module("redis")
    return redis.from_url(settings.redis_url, socket_connect_timeout=0.2, socket_timeout=0.2)


async def ensure_pending_report(db: AsyncSession, session: PracticeSession, user_id: str) -> tuple[SessionReport, bool]:
    """Return the report row for a session, creating a pending one if missing.

    Returns ``(report, created)`` where ``created`` is ``True`` only when a new
    pending row was inserted. This is idempotent: ending the same session twice
    reuses the existing row rather than creating a duplicate.
    """

    existing = (await db.execute(select(SessionReport).where(SessionReport.session_id == session.id))).scalars().first()
    if existing is not None:
        return existing, False
    report = SessionReport(
        user_id=user_id,
        session_id=session.id,
        status=STATUS_PENDING,
        overall_score=0.0,
        cefr_estimate="",
        dimension_scores={},
        summary_zh="",
        summary_en="",
    )
    db.add(report)
    await db.flush()
    return report, True


async def queue_report(db: AsyncSession, session: PracticeSession, user_id: str) -> SessionReport:
    """Mark the session report as pending and schedule the analysis job.

    Returns the pending (or already existing) report row immediately so the
    session-end path stays fast. When no worker is configured the job runs
    locally as a fallback before the session is considered fully analysed.

    The caller's transaction (including the pending report row) is committed
    *before* the job becomes poppable so a worker on another connection always
    sees the row. Otherwise a fast worker could pop the job, fail to find the
    row, and insert a duplicate that races the unique ``session_id`` constraint.
    """

    settings = get_settings()
    report, created = await ensure_pending_report(db, session, user_id)
    status_before_commit = report.status

    session_id = session.id

    # Commit the pending row (plus any caller-side changes such as the ended
    # session and audit entries) so it is durable and visible to other
    # connections before we enqueue or run the job.
    await db.commit()
    await db.refresh(report)

    # Decide whether to (re-)enqueue. Only a freshly created row or a previously
    # failed report needs a job:
    #   * ready    -> already analysed, nothing to do.
    #   * pending  -> a job is already queued (or running) from an earlier end
    #                 call; re-enqueueing would make the worker redo the same
    #                 analysis on every retried request, so skip it.
    #   * failed   -> retry by enqueueing again.
    should_enqueue = created or status_before_commit == STATUS_FAILED
    if not should_enqueue:
        return report

    if _redis_enabled(settings):
        try:
            client = _redis_client(settings)
            client.rpush(settings.report_queue_name, session_id)
            return report
        except Exception as exc:  # noqa: BLE001 - degrade to local run, never drop the report
            # A configured queue is unreachable. Do not fail silently: emit one
            # structured warning so operators can see the outage, and record an
            # audit marker on the report row before degrading to local
            # generation (which keeps the user-facing flow alive).
            logger.warning(
                "report_enqueue_failed: queue unreachable, degrading to local run",
                extra={
                    "degraded": True,
                    "session_id": session_id,
                    "queue": settings.report_queue_name,
                    "error_class": type(exc).__name__,
                },
            )
            await _mark_enqueue_degraded(db, session_id)

    # Local fallback: run the analysis synchronously in-process. The pending row
    # is already committed above, so the worker reads a consistent snapshot and
    # operates on its own session, mirroring the out-of-process worker.
    await run_report_job(session_id)
    await db.refresh(report)
    return report


async def _mark_enqueue_degraded(db: AsyncSession, session_id: str) -> None:
    """Persist an audit marker noting the report ran via the degraded local path.

    Best-effort: the operational signal is the structured warning above, so a
    failure to write the marker must never break the user-facing flow.
    """

    try:
        report = (await db.execute(select(SessionReport).where(SessionReport.session_id == session_id))).scalars().first()
        if report is not None and report.status == STATUS_PENDING:
            report.error = DEGRADED_ENQUEUE_NOTE
            await db.commit()
    except Exception:  # noqa: BLE001 - marker is advisory only
        await db.rollback()


async def _collect_analysis_input(db: AsyncSession, session_id: str) -> dict[str, Any]:
    """Gather turns, transcripts, audio, corrections, and pronunciation metrics."""

    turns = list((await db.execute(select(ConversationTurn).where(ConversationTurn.session_id == session_id).order_by(ConversationTurn.turn_index))).scalars().all())
    segments = list((await db.execute(select(TranscriptSegment).where(TranscriptSegment.session_id == session_id).order_by(TranscriptSegment.created_at))).scalars().all())
    assets = list((await db.execute(select(AudioAsset).where(AudioAsset.session_id == session_id))).scalars().all())
    corrections = list((await db.execute(select(Correction).where(Correction.session_id == session_id).order_by(Correction.created_at))).scalars().all())
    pronunciations = list((await db.execute(select(PronunciationAssessment).where(PronunciationAssessment.session_id == session_id))).scalars().all())

    transcript = "\n".join(f"{turn.speaker}: {turn.text}" for turn in turns)
    return {
        "transcript": transcript,
        "turns": [{"speaker": turn.speaker, "text": turn.text, "turn_index": turn.turn_index} for turn in turns],
        "segments": [{"speaker": segment.speaker, "text": segment.text, "confidence": segment.confidence} for segment in segments],
        "audio_assets": [{"object_key": asset.object_key, "duration_sec": asset.duration_sec} for asset in assets],
        "corrections": [{"error_type": item.error_type, "original": item.original, "corrected": item.corrected, "severity": item.severity} for item in corrections],
        "pronunciation": [{"score": item.score, "completeness": item.completeness, "intelligibility": item.intelligibility} for item in pronunciations],
    }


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
            goals = list(dict.fromkeys([*scenario.goals, *session_goals]))
        rubric = (
            (
                await db.execute(
                    select(Rubric).where(
                        Rubric.scenario_id == session_scenario_id,
                        Rubric.is_active.is_(True),
                    )
                )
            )
            .scalars()
            .first()
        )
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
    """Map rubric dimensions onto generic dimension scores with evidence."""

    numeric = [float(value) for value in generic_scores.values() if isinstance(value, int | float)]
    default_score = round(sum(numeric) / len(numeric), 1) if numeric else 75.0
    correction_evidence = "; ".join(_snippet(f"{c.original} -> {c.corrected}") for c in corrections[:2] if c.corrected)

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
    """Build rubric-aware fields layered on top of the generic payload."""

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


def _analysis_messages(analysis: dict[str, Any]) -> list[dict[str, str]]:
    correction_lines = "; ".join(f"{item['original']} -> {item['corrected']}" for item in analysis["corrections"])
    user_content = (
        f"Transcript:\n{analysis['transcript'] or 'No transcript available.'}\n\n"
        f"Corrections: {correction_lines or 'none'}\n"
        f"Audio segments: {len(analysis['audio_assets'])}\n"
        f"Pronunciation samples: {len(analysis['pronunciation'])}"
    )
    return [
        {"role": "system", "content": REPORT_SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


async def _load_or_create_report(db: AsyncSession, session: PracticeSession) -> SessionReport:
    """Return the report row, creating it if missing without racing the unique
    ``session_id`` constraint.

    The worker may pop a job whose pending row is missing (e.g. a stale enqueue
    or an aborted transaction). Creating it naively risks two workers inserting
    concurrently and violating the unique ``session_id`` constraint, so on an
    :class:`IntegrityError` we roll back and re-read the row another writer just
    committed instead of inserting a duplicate.
    """

    report = (await db.execute(select(SessionReport).where(SessionReport.session_id == session.id))).scalars().first()
    if report is not None:
        return report
    report, _ = await ensure_pending_report(db, session, session.user_id)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        report = (await db.execute(select(SessionReport).where(SessionReport.session_id == session.id))).scalars().first()
        if report is None:  # pragma: no cover - defensive: row must exist after a conflict
            raise
    await db.refresh(report)
    return report


async def run_report_job(session_id: str) -> SessionReport | None:
    """Run the analysis job for a session and update its report row.

    Idempotent and safe to retry: it loads the report keyed by ``session_id``,
    increments the attempt counter, and writes ``ready`` on success or
    ``failed`` on error without creating a duplicate report.

    Retries are capped by ``report_job_max_attempts``: once the attempt counter
    reaches the cap the report is left permanently ``failed`` and the job does
    no further work, so a poison job cannot be retried forever.
    """

    settings = get_settings()
    async with AsyncSessionLocal() as db:
        session = await db.get(PracticeSession, session_id)
        if session is None:
            return None
        report = await _load_or_create_report(db, session)
        if report.status == STATUS_READY:
            return report

        # Stop retrying once the cap is reached: leave the report failed.
        if report.attempts >= settings.report_job_max_attempts:
            if report.status != STATUS_FAILED:
                report.status = STATUS_FAILED
                if not report.error:
                    report.error = "max_attempts_exceeded"
                await db.commit()
                await db.refresh(report)
            return report

        # Persist the attempt bump before risky work so a failure mid-flight is
        # still reflected in the retry counter after a rollback.
        report.attempts += 1
        report.status = STATUS_PENDING
        report.error = None
        await db.commit()

        try:
            analysis = await _collect_analysis_input(db, session_id)
            context = await load_report_context(db, session.scenario_id, session_id, list(session.learning_goals or []))
            report_json, status = await BailianClient().chat_contract(purpose="report", messages=_analysis_messages(analysis))
            _apply_report_json(report, report_json, context)
            report.status = STATUS_READY
            report.error = None
            _add_recommended_vocabulary(db, report)
            db.add(
                ModelCallLog(
                    user_id=report.user_id,
                    session_id=session_id,
                    model_name=settings.aliyun_bailian_text_model,
                    call_type="report",
                    status=status,
                )
            )
            await db.commit()
            await db.refresh(report)
            return report
        except Exception as exc:  # noqa: BLE001 - record failure for retry
            await db.rollback()
            failed = (await db.execute(select(SessionReport).where(SessionReport.session_id == session_id))).scalars().first()
            if failed is not None:
                failed.status = STATUS_FAILED
                failed.error = str(exc)[:500]
                await db.commit()
            return failed


def _apply_report_json(report: SessionReport, report_json: dict[str, Any], context: ReportContext) -> None:
    rubric_fields = assemble_report_fields(report_json, context)
    report.overall_score = float(rubric_fields["overall_score"])
    report.cefr_estimate = str(report_json.get("cefr_estimate", "B1"))
    report.dimension_scores = rubric_fields["dimension_scores"]
    report.summary_zh = str(report_json.get("summary_zh", ""))
    report.summary_en = str(report_json.get("summary_en", ""))
    report.strengths = report_json.get("strengths", [])
    report.weaknesses = report_json.get("weaknesses", [])
    report.top_corrections = report_json.get("top_corrections", [])
    report.recommended_phrases = rubric_fields["recommended_phrases"]
    report.next_actions = report_json.get("next_actions", [])
    report.rubric_id = rubric_fields["rubric_id"]
    report.rubric_scores = rubric_fields["rubric_scores"]
    report.goal_completion = rubric_fields["goal_completion"]
    report.target_phrase_usage = rubric_fields["target_phrase_usage"]


def _add_recommended_vocabulary(db: AsyncSession, report: SessionReport) -> None:
    for phrase in report.recommended_phrases[:3]:
        db.add(VocabularyItem(user_id=report.user_id, phrase=phrase, example_sentence=phrase))


async def process_next_job(timeout: int = 5) -> str | None:
    """Pop one session id from the Redis queue and run its analysis job.

    Returns the processed session id, or ``None`` when the queue is empty or
    Redis is unavailable. Intended for the worker loop below.
    """

    settings = get_settings()
    if not settings.redis_url:
        return None
    client = _redis_client(settings)
    popped = await asyncio.to_thread(client.blpop, [settings.report_queue_name], timeout)
    if not popped:
        return None
    _, raw = popped
    session_id = raw.decode() if isinstance(raw, bytes) else str(raw)
    await run_report_job(session_id)
    return session_id


async def worker_loop() -> None:  # pragma: no cover - long running process
    """Continuously process queued report jobs."""

    while True:
        try:
            await process_next_job()
        except Exception:  # noqa: BLE001 - keep the worker alive across job errors
            await asyncio.sleep(1)


if __name__ == "__main__":  # pragma: no cover - manual worker entrypoint
    asyncio.run(worker_loop())
