import asyncio
from typing import Any

import jwt
import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai.bailian import CORRECTION_SYSTEM_PROMPT, BailianClient
from backend.app.ai.realtime import BailianRealtimeClient, FallbackRealtimeSession, RealtimeSession
from backend.app.api.v1.common import add_audit, ensure_session_owner, next_turn_index
from backend.app.core.config import get_settings
from backend.app.core.security import decode_access_token
from backend.app.db.models import ConversationTurn, Correction, MistakeItem, ModelCallLog, PracticeSession, TranscriptSegment, User, utcnow
from backend.app.db.session import AsyncSessionLocal
from backend.app.schemas import CorrectionOut, ReportOut
from backend.app.services.report_jobs import queue_report

router = APIRouter()
logger = structlog.get_logger(__name__)


async def _authenticate_ws(websocket: WebSocket, db: AsyncSession, token: str | None) -> User | None:
    """Resolve the practice WebSocket user.

    Prefers the HttpOnly session cookie sent with the handshake (no browser-readable
    token), then falls back to a short-lived realtime/session token query parameter.
    """
    candidate = websocket.cookies.get(get_settings().session_cookie_name) or token
    if not candidate:
        return None
    try:
        payload = decode_access_token(candidate)
    except jwt.PyJWTError:
        return None
    user = await db.get(User, payload.get("sub"))
    if user is None or user.status != "active":
        return None
    return user


@router.websocket("/ws/practice/{session_id}")
async def practice_ws(websocket: WebSocket, session_id: str, token: str | None = None) -> None:
    await websocket.accept()
    async with AsyncSessionLocal() as db:
        try:
            user = await _authenticate_ws(websocket, db, token)
            if user is None:
                await websocket.send_json({"type": "error", "payload": {"message": "invalid_token"}})
                await websocket.close(code=4401)
                return
            session = await ensure_session_owner(db, session_id, user)
            # Reconnecting to an already-active session must not create a
            # duplicate start record; only the first connection records the start.
            resumed = session.status == "active"
            session.status = "active"
            session.started_at = session.started_at or utcnow()
            if not resumed:
                add_audit(db, user, "practice.session.websocket_start", "practice_session", session.id)
            await db.commit()
            await websocket.send_json(
                {
                    "type": "session.ready",
                    "payload": {"session_id": session.id, "resumed": resumed, "fallback": not BailianRealtimeClient().credentials_available},
                }
            )
            await _serve_session(websocket, db, user, session)
        except WebSocketDisconnect:
            return


class _Relay:
    """Per-WebSocket relay state shared between the reader and sender loops.

    The reader loop consumes browser messages (buffering audio appends, handling
    commits / barge-in / end). Outbound provider events are pushed onto a queue and
    drained by a dedicated sender task, so reading the next browser frame never
    blocks on provider event forwarding. ``fallback_announced`` ensures the
    ``provider.fallback`` transition is emitted and audited at most once.
    """

    def __init__(self, websocket: WebSocket, db: AsyncSession, user: User, session: PracticeSession) -> None:
        self.websocket = websocket
        self.db = db
        self.user = user
        self.session = session
        self.realtime = BailianRealtimeClient()
        self.provider: RealtimeSession | None = None
        self.outbound: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()
        # Serializes turns so persisted turn indices and emitted event order stay
        # sane when commits arrive close together.
        self.turn_lock = asyncio.Lock()
        # Guards every AsyncSession commit; the session is not concurrency-safe and
        # the reader loop (barge-in / fallback audit) and turn tasks can overlap.
        self.db_lock = asyncio.Lock()
        self.fallback_announced = False

    async def emit(self, message: dict[str, Any]) -> None:
        await self.outbound.put(message)

    async def ensure_provider(self) -> RealtimeSession:
        if self.provider is None:
            self.provider = await self._open_provider()
        return self.provider

    async def _open_provider(self) -> RealtimeSession:
        """Open the provider relay, degrading to the deterministic fallback on failure.

        The gateway already accepted the client WebSocket before any provider
        connection is attempted. If a credential is configured but invalid or the
        provider is unreachable, ``open_session`` raises after acceptance (e.g.
        ``websockets`` raises ``InvalidStatus`` on HTTP 401). Letting that propagate
        would kill the relay, the client would reconnect, and the cycle would repeat
        so the practice room records zero turns forever. Instead we surface the
        transition on the WS contract, log one warning, audit it, and serve the
        fallback relay for the rest of the session.
        """
        try:
            return await self.realtime.open_session()
        except Exception as exc:  # noqa: BLE001 - any connect/start failure degrades to fallback
            await self.announce_fallback("provider_open_failed", str(exc))
            return FallbackRealtimeSession()

    async def announce_fallback(self, reason: str, detail: str) -> None:
        """Surface a provider->fallback transition exactly once.

        Emits a structured ``provider.fallback`` event to the client, writes one
        structured warning log, and records an audit entry so a degraded session is
        never silently masked as a healthy provider turn.
        """
        if self.fallback_announced:
            return
        self.fallback_announced = True
        # Stable warning event string (the reason field distinguishes open-failure
        # from mid-turn failure) so a single degraded transition logs exactly once.
        logger.warning("provider realtime connection failed, using fallback", reason=reason, error=detail)
        async with self.db_lock:
            add_audit(
                self.db,
                self.user,
                "practice.session.provider_fallback",
                "practice_session",
                self.session.id,
                metadata={"reason": reason},
            )
            await self.db.commit()
        await self.emit({"type": "provider.fallback", "payload": {"reason": reason}})


async def _serve_session(websocket: WebSocket, db: AsyncSession, user: User, session: PracticeSession) -> None:
    relay = _Relay(websocket, db, user, session)
    sender = asyncio.create_task(_sender_loop(relay))
    turn_tasks: set[asyncio.Task[None]] = set()
    try:
        await _reader_loop(relay, turn_tasks)
    finally:
        # Drain any in-flight turn so its events/correction are not lost, then stop
        # the sender and release the provider connection.
        if turn_tasks:
            await asyncio.gather(*turn_tasks, return_exceptions=True)
        await relay.outbound.put(None)
        await sender
        if relay.provider is not None:
            await relay.provider.close()


async def _sender_loop(relay: _Relay) -> None:
    """Forward queued provider/relay events to the browser until sentinel."""
    while True:
        message = await relay.outbound.get()
        if message is None:
            return
        try:
            await relay.websocket.send_json(message)
        except (WebSocketDisconnect, RuntimeError):
            # Client gone; stop forwarding. Reader loop handles teardown.
            return


async def _reader_loop(relay: _Relay, turn_tasks: set[asyncio.Task[None]]) -> None:
    """Read browser messages without blocking on provider event forwarding."""
    # Buffered text drafts streamed via audio.append frames; flushed on commit.
    pending_text: str | None = None
    has_audio = False
    websocket = relay.websocket
    db = relay.db
    user = relay.user
    session = relay.session
    while True:
        event = await websocket.receive_json()
        event_type = event.get("type")
        payload = event.get("payload", {})
        if event_type == "audio.append":
            # Buffer only: append audio to the provider and remember the latest
            # draft text. No turn and no response are created per frame; with the
            # mic open this fires ~10x/second so committing here would create
            # roughly ten full turns per second.
            provider = await relay.ensure_provider()
            audio_payload = payload.get("audio")
            if isinstance(audio_payload, str) and audio_payload:
                await provider.append_audio(audio_payload)
                has_audio = True
            text_payload = payload.get("text")
            if isinstance(text_payload, str) and text_payload:
                pending_text = text_payload
        elif event_type == "audio.commit":
            # Explicit utterance end: commit the buffered audio as one turn. The
            # turn runs as a tracked task so the reader keeps consuming frames; a
            # lock serializes turns so persisted indices and event order stay sane.
            await relay.ensure_provider()
            text_payload = payload.get("text")
            if isinstance(text_payload, str) and text_payload:
                pending_text = text_payload
            task = asyncio.create_task(_handle_turn(relay, pending_text, has_audio))
            turn_tasks.add(task)
            task.add_done_callback(turn_tasks.discard)
            pending_text = None
            has_audio = False
        elif event_type == "barge_in":
            if relay.provider is not None:
                await relay.provider.cancel_response()
            async with relay.db_lock:
                add_audit(db, user, "practice.session.barge_in", "practice_session", session.id)
                await db.commit()
            await relay.emit({"type": "ai.interrupted", "payload": {"ok": True}})
        elif event_type == "end":
            # Finish any in-flight turn before computing the report so its turn is
            # counted, then tear down.
            if turn_tasks:
                await asyncio.gather(*turn_tasks, return_exceptions=True)
            session_id_for_log = session.id
            try:
                async with relay.db_lock:
                    session.status = "ended"
                    session.ended_at = utcnow()
                    add_audit(db, user, "practice.session.websocket_end", "practice_session", session.id)
                    report = await queue_report(db, session, user.id)
                    await db.commit()
            except Exception as exc:
                # Roll back the failed end attempt. The rollback reverts the
                # uncommitted status/ended_at changes and expires the session
                # instance, leaving it un-ended so the learner can retry "end".
                async with relay.db_lock:
                    await db.rollback()
                    await db.refresh(session)
                    await db.refresh(user)
                logger.warning(
                    "practice.session.end_failed",
                    session_id=session_id_for_log,
                    error=type(exc).__name__,
                )
                await relay.emit({"type": "session.error", "payload": {"reason": "report_failed"}})
                continue
            await relay.emit({"type": "session.ended", "payload": ReportOut.model_validate(report).model_dump(mode="json")})
            # Drain the sender so session.ended reaches the client before close.
            await relay.outbound.put(None)
            await _drain_then_close(relay)
            return
        else:
            await relay.emit({"type": "pong", "payload": {"received": event_type}})


async def _drain_then_close(relay: _Relay) -> None:
    """Wait for the queued tail (including the sentinel) to flush, then close."""
    await relay.outbound.join()
    await relay.websocket.close()


async def _handle_turn(relay: _Relay, pending_text: str | None, has_audio: bool) -> None:
    """Commit one buffered utterance and persist a single turn plus correction.

    Audio frames were already streamed to the provider via ``append_audio`` during
    ``audio.append`` events. Here we only commit the buffer, request one response,
    stream the resulting deltas, and write exactly one user turn and AI turn.

    If the provider raises mid-turn we do NOT persist a fabricated provider success:
    the failure is surfaced on the WS contract (``provider.fallback``), audited, and
    the turn is completed through the deterministic fallback relay with metadata
    marking it as fallback-sourced.
    """
    async with relay.turn_lock:
        await _handle_turn_locked(relay, pending_text, has_audio)


async def _handle_turn_locked(relay: _Relay, pending_text: str | None, has_audio: bool) -> None:
    db = relay.db
    user = relay.user
    session = relay.session
    text = str(pending_text or "I want improve my English for interviews.")
    ai_text = "Good. Now add one specific result so your answer sounds stronger."
    audio_deltas: list[str] = []
    turn_source = "provider"

    if has_audio:
        provider = await relay.ensure_provider()
        try:
            ai_text, audio_deltas = await _stream_response(provider, ai_text)
            turn_source = "fallback" if getattr(provider, "fallback", False) else "provider"
        except Exception as exc:  # noqa: BLE001 - mid-turn provider failure forces fallback
            # A provider error mid-response must never persist as a fabricated
            # success. Surface it, then complete the turn via the deterministic
            # fallback relay and mark the turn metadata as fallback-sourced.
            await relay.announce_fallback("provider_response_failed", str(exc))
            relay.provider = FallbackRealtimeSession()
            ai_text, audio_deltas = await _stream_response(relay.provider, ai_text)
            turn_source = "fallback"

    async with relay.db_lock:
        user_turn = ConversationTurn(
            session_id=session.id,
            turn_index=await next_turn_index(db, session.id),
            speaker="user",
            text=text,
            metadata_json={"source": "websocket", "audio_chunk": has_audio, "turn_source": turn_source},
        )
        db.add(user_turn)
        await db.flush()
        db.add(TranscriptSegment(session_id=session.id, turn_id=user_turn.id, speaker="user", text=text, confidence=0.86))
        correction = await create_correction(db, user, session, user_turn)
        ai_turn = ConversationTurn(
            session_id=session.id,
            turn_index=await next_turn_index(db, session.id),
            speaker="ai",
            text=ai_text,
            metadata_json={"turn_source": turn_source},
        )
        db.add(ai_turn)
        db.add(TranscriptSegment(session_id=session.id, turn_id=ai_turn.id, speaker="ai", text=ai_text, confidence=1.0))
        await db.commit()

    await relay.emit({"type": "input.transcript.delta", "payload": {"text": text}})
    await relay.emit({"type": "ai.text.delta", "payload": {"text": ai_text}})
    emitted_audio = False
    for delta in audio_deltas:
        if delta:
            await relay.emit({"type": "ai.audio.delta", "payload": {"audio": delta}})
            emitted_audio = True
    if emitted_audio:
        await relay.emit({"type": "ai.audio.done", "payload": {"ok": True}})
    await relay.emit({"type": "correction.card", "payload": CorrectionOut.model_validate(correction).model_dump(mode="json")})


async def _stream_response(provider: RealtimeSession, default_text: str) -> tuple[str, list[str]]:
    """Commit the buffer, request one response, and collect its streamed deltas.

    Raises whatever the provider raises so the caller can decide on fallback; this
    keeps mid-turn failures from being silently swallowed.
    """
    await provider.commit_audio()
    await provider.create_response()
    transcript_parts: list[str] = []
    text_parts: list[str] = []
    audio_deltas: list[str] = []
    async for item in provider.events(timeout=30):
        item_type = item.get("type")
        if item_type == "response.audio_transcript.delta":
            transcript_parts.append(str(item.get("delta", "")))
        elif item_type == "response.text.delta":
            text_parts.append(str(item.get("delta", "")))
        elif item_type == "response.audio.delta":
            audio_deltas.append(str(item.get("delta", "")))
    if text_parts:
        return "".join(text_parts), audio_deltas
    if transcript_parts:
        return "".join(transcript_parts), audio_deltas
    return default_text, audio_deltas


async def create_correction(db: AsyncSession, user: User, session: PracticeSession, turn: ConversationTurn) -> Correction:
    data, status = await BailianClient().chat_contract(
        purpose="correction",
        messages=[
            {"role": "system", "content": CORRECTION_SYSTEM_PROMPT},
            {"role": "user", "content": f"Learner turn:\n{turn.text}"},
        ],
    )
    errors = data.get("errors") or []
    positive_feedback = str(data.get("positive_feedback") or data.get("turn_summary") or "")
    if errors:
        first = errors[0]
        correction = Correction(
            user_id=user.id,
            session_id=session.id,
            turn_id=turn.id,
            error_type=str(first.get("error_type", "expression")),
            severity=int(first.get("severity", 1)),
            original=str(first.get("original", turn.text)),
            corrected=str(first.get("corrected", turn.text)),
            better_expression=str(first.get("better_expression", "")),
            explanation_zh=str(first.get("explanation_zh", "")),
            practice_sentence=str(first.get("practice_sentence", "")),
            should_interrupt=bool(first.get("should_interrupt", False)),
            status="open",
        )
        db.add(correction)
        db.add(MistakeItem(user_id=user.id, correction_id=correction.id, category=correction.error_type, original=correction.original, corrected=correction.corrected, note=correction.explanation_zh))
    else:
        # Legitimate "no mistakes in this turn" case: emit a positive-feedback
        # card instead of fabricating an identical-text correction. No
        # MistakeItem is recorded because there is nothing to review.
        correction = Correction(
            user_id=user.id,
            session_id=session.id,
            turn_id=turn.id,
            error_type="none",
            severity=0,
            original=turn.text,
            corrected=turn.text,
            better_expression="",
            explanation_zh=positive_feedback,
            practice_sentence="",
            should_interrupt=False,
            status="clean",
        )
        db.add(correction)
    db.add(ModelCallLog(user_id=user.id, session_id=session.id, turn_id=turn.id, model_name=get_settings().aliyun_bailian_text_model, call_type="correction", status=status))
    return correction
