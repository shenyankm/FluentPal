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
from backend.app.services.rubric_scoring import RubricContext, build_rubric_evaluation

logger = logging.getLogger("backend.app.services.report_jobs")

STATUS_PENDING = "pending"
STATUS_READY = "ready"
STATUS_FAILED = "failed"

# Marker recorded on the report when a configured queue is unreachable and the
# job falls back to in-process generation, so operators can audit the outage.
DEGRADED_ENQUEUE_NOTE = "degraded: queue unreachable, ran report locally"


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


async def _load_rubric_context(db: AsyncSession, scenario_id: str | None) -> RubricContext | None:
    """Load the scenario's active rubric, dimensions, goals, and target phrases.

    Returns ``None`` when the session has no scenario, the scenario has no active
    rubric, or the rubric has no dimensions. The caller treats ``None`` as "no
    rubric available" and keeps the generic fallback so report generation never
    fails for missing rubric data.
    """

    if not scenario_id:
        return None
    scenario = await db.get(Scenario, scenario_id)
    if scenario is None:
        return None
    rubric = (await db.execute(select(Rubric).where(Rubric.scenario_id == scenario_id, Rubric.is_active.is_(True)).order_by(Rubric.created_at))).scalars().first()
    if rubric is None:
        return None
    dimensions = list((await db.execute(select(RubricDimension).where(RubricDimension.rubric_id == rubric.id).order_by(RubricDimension.created_at))).scalars().all())
    if not dimensions:
        return None
    phrases = list((await db.execute(select(ScenarioPhrase).where(ScenarioPhrase.scenario_id == scenario_id).order_by(ScenarioPhrase.created_at))).scalars().all())
    return RubricContext(
        rubric_id=rubric.id,
        rubric_title=rubric.title,
        dimensions=[{"name": dim.name, "weight": dim.weight, "description": dim.description} for dim in dimensions],
        goals=list(scenario.goals or []),
        target_phrases=[{"text": phrase.text, "translation": phrase.translation} for phrase in phrases],
    )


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
            rubric_context = await _load_rubric_context(db, session.scenario_id)
            report_json, status = await BailianClient().chat_contract(purpose="report", messages=_analysis_messages(analysis))
            _apply_report_json(report, report_json)
            _apply_rubric_evaluation(report, rubric_context, report_json, analysis)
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


def _apply_report_json(report: SessionReport, report_json: dict[str, Any]) -> None:
    report.overall_score = float(report_json.get("overall_score", 78))
    report.cefr_estimate = str(report_json.get("cefr_estimate", "B1"))
    report.dimension_scores = report_json.get("dimension_scores", {})
    report.summary_zh = str(report_json.get("summary_zh", ""))
    report.summary_en = str(report_json.get("summary_en", ""))
    report.strengths = report_json.get("strengths", [])
    report.weaknesses = report_json.get("weaknesses", [])
    report.top_corrections = report_json.get("top_corrections", [])
    report.recommended_phrases = report_json.get("recommended_phrases", [])
    report.next_actions = report_json.get("next_actions", [])


def _apply_rubric_evaluation(
    report: SessionReport,
    context: RubricContext | None,
    report_json: dict[str, Any],
    analysis: dict[str, Any],
) -> None:
    """Layer rubric-aware scores onto the report, preserving the generic fallback.

    When the scenario has an active rubric (``context`` is not ``None``) this
    records per-dimension scores with evidence, goal completion statuses, and
    target-phrase usage, and replaces the headline ``overall_score`` /
    ``dimension_scores`` with rubric-weighted values. When ``context`` is
    ``None`` the generic dimensions written by :func:`_apply_report_json` are
    left untouched, so missing rubric data never changes the existing behaviour.
    """

    if context is None or not context.has_rubric:
        report.rubric_id = None
        report.rubric_dimension_scores = []
        report.goal_completions = []
        report.phrase_usage = []
        return

    generic_scores = report_json.get("dimension_scores", {}) or {}
    evaluation = build_rubric_evaluation(
        context,
        generic_scores=generic_scores,
        turns=analysis.get("turns", []),
        corrections=analysis.get("corrections", []),
    )
    report.rubric_id = evaluation["rubric_id"]
    report.rubric_dimension_scores = evaluation["rubric_dimension_scores"]
    report.goal_completions = evaluation["goal_completions"]
    report.phrase_usage = evaluation["phrase_usage"]

    # Replace the headline dimension scores with the rubric dimensions so the
    # report's primary numbers reflect the scenario's rubric, not the generic
    # set. The weighted overall (when available) becomes the headline score.
    report.dimension_scores = {item["name"]: item["score"] for item in evaluation["rubric_dimension_scores"]}
    if evaluation["overall_score"] is not None:
        report.overall_score = float(evaluation["overall_score"])

    # Surface unused target phrases as recommended phrases so the learner sees
    # what to practise next, without dropping the model's own suggestions.
    unused = [item["text"] for item in evaluation["phrase_usage"] if not item["used"]]
    if unused:
        merged = list(dict.fromkeys([*unused, *report.recommended_phrases]))
        report.recommended_phrases = merged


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
