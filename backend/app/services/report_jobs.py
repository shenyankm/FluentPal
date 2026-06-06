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
from importlib import import_module
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai.bailian import BailianClient
from backend.app.core.config import Settings, get_settings
from backend.app.db.models import (
    AudioAsset,
    ConversationTurn,
    Correction,
    PracticeSession,
    PronunciationAssessment,
    SessionReport,
    TranscriptSegment,
    VocabularyItem,
)
from backend.app.db.session import AsyncSessionLocal

STATUS_PENDING = "pending"
STATUS_READY = "ready"
STATUS_FAILED = "failed"


def _redis_enabled(settings: Settings) -> bool:
    return bool(settings.redis_url) and settings.report_worker_enabled


def _redis_client(settings: Settings) -> Any:
    redis: Any = import_module("redis")
    return redis.from_url(settings.redis_url, socket_connect_timeout=0.2, socket_timeout=0.2)


async def ensure_pending_report(db: AsyncSession, session: PracticeSession, user_id: str) -> SessionReport:
    """Return the report row for a session, creating a pending one if missing.

    This is idempotent: ending the same session twice reuses the existing row
    rather than creating a duplicate.
    """

    existing = (await db.execute(select(SessionReport).where(SessionReport.session_id == session.id))).scalars().first()
    if existing is not None:
        return existing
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
    return report


async def queue_report(db: AsyncSession, session: PracticeSession, user_id: str) -> SessionReport:
    """Mark the session report as pending and schedule the analysis job.

    Returns the pending (or already existing) report row immediately so the
    session-end path stays fast. When no worker is configured the job runs
    locally as a fallback before the session is considered fully analysed.
    """

    settings = get_settings()
    report = await ensure_pending_report(db, session, user_id)
    if report.status == STATUS_READY:
        return report

    session_id = session.id

    if _redis_enabled(settings):
        try:
            client = _redis_client(settings)
            client.rpush(settings.report_queue_name, session_id)
            return report
        except Exception:
            # Fall through to local execution when the queue is unreachable.
            pass

    # Local fallback: run the analysis synchronously in-process. We commit the
    # caller's session first so the worker reads a consistent snapshot and then
    # operates on its own session, mirroring the out-of-process worker.
    await db.commit()
    await run_report_job(session_id)
    await db.refresh(report)
    return report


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
        {"role": "system", "content": "Return a JSON English speaking practice report based on the transcript, corrections, and pronunciation metrics."},
        {"role": "user", "content": user_content},
    ]


async def run_report_job(session_id: str) -> SessionReport | None:
    """Run the analysis job for a session and update its report row.

    Idempotent and safe to retry: it loads the report keyed by ``session_id``,
    increments the attempt counter, and writes ``ready`` on success or
    ``failed`` on error without creating a duplicate report.
    """

    async with AsyncSessionLocal() as db:
        session = await db.get(PracticeSession, session_id)
        if session is None:
            return None
        report = (await db.execute(select(SessionReport).where(SessionReport.session_id == session_id))).scalars().first()
        if report is None:
            report = await ensure_pending_report(db, session, session.user_id)
        if report.status == STATUS_READY:
            return report

        # Persist the attempt bump before risky work so a failure mid-flight is
        # still reflected in the retry counter after a rollback.
        report.attempts += 1
        report.status = STATUS_PENDING
        report.error = None
        await db.commit()

        try:
            analysis = await _collect_analysis_input(db, session_id)
            report_json = await BailianClient().chat_json(purpose="report", messages=_analysis_messages(analysis))
            _apply_report_json(report, report_json)
            report.status = STATUS_READY
            report.error = None
            _add_recommended_vocabulary(db, report)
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
