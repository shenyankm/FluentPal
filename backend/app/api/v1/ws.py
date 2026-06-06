import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai.bailian import BailianClient
from backend.app.ai.realtime import BailianRealtimeClient, FallbackRealtimeSession, RealtimeSession
from backend.app.api.v1.common import add_audit, ensure_session_owner, next_turn_index
from backend.app.api.v1.practice import ensure_report
from backend.app.core.config import get_settings
from backend.app.core.security import decode_access_token
from backend.app.db.models import ConversationTurn, Correction, MistakeItem, ModelCallLog, PracticeSession, TranscriptSegment, User, utcnow
from backend.app.db.session import AsyncSessionLocal
from backend.app.schemas import CorrectionOut, ReportOut

router = APIRouter()
logger = structlog.get_logger(__name__)


@router.websocket("/ws/practice/{session_id}")
async def practice_ws(websocket: WebSocket, session_id: str, token: str | None = None) -> None:
    await websocket.accept()
    async with AsyncSessionLocal() as db:
        try:
            if token:
                payload = decode_access_token(token)
                user = await db.get(User, payload.get("sub"))
            else:
                user = None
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


async def _open_provider(realtime: BailianRealtimeClient) -> RealtimeSession:
    """Open the provider relay, degrading to the deterministic fallback on failure.

    The gateway already accepted the client WebSocket before any provider
    connection is attempted. If a credential is configured but invalid or the
    provider is unreachable, ``open_session`` raises after acceptance (e.g.
    ``websockets`` raises ``InvalidStatus`` on HTTP 401). Letting that propagate
    would kill the relay, the client would reconnect, and the cycle would repeat
    so the practice room records zero turns forever. Instead we log one warning
    and serve the fallback relay for the rest of the session.
    """
    try:
        return await realtime.open_session()
    except Exception as exc:  # noqa: BLE001 - any connect/start failure degrades to fallback
        logger.warning("provider realtime connection failed, using fallback", error=str(exc))
        return FallbackRealtimeSession()


async def _serve_session(websocket: WebSocket, db: AsyncSession, user: User, session: PracticeSession) -> None:
    realtime = BailianRealtimeClient()
    provider: RealtimeSession | None = None
    # Buffered text drafts streamed via audio.append frames; flushed on commit.
    pending_text: str | None = None
    has_audio = False
    try:
        while True:
            event = await websocket.receive_json()
            event_type = event.get("type")
            payload = event.get("payload", {})
            if event_type == "audio.append":
                # Buffer only: append audio to the provider and remember the latest
                # draft text. No turn and no response are created per frame; with the
                # mic open this fires ~10x/second so committing here would create
                # roughly ten full turns per second.
                if provider is None:
                    provider = await _open_provider(realtime)
                audio_payload = payload.get("audio")
                if isinstance(audio_payload, str) and audio_payload:
                    await provider.append_audio(audio_payload)
                    has_audio = True
                text_payload = payload.get("text")
                if isinstance(text_payload, str) and text_payload:
                    pending_text = text_payload
            elif event_type == "audio.commit":
                # Explicit utterance end: commit buffered audio, create one response,
                # stream its events, and persist exactly one ConversationTurn plus
                # correction for the utterance.
                if provider is None:
                    provider = await _open_provider(realtime)
                text_payload = payload.get("text")
                if isinstance(text_payload, str) and text_payload:
                    pending_text = text_payload
                await _handle_turn(websocket, db, user, session, provider, pending_text, has_audio)
                pending_text = None
                has_audio = False
            elif event_type == "barge_in":
                if provider is not None:
                    await provider.cancel_response()
                add_audit(db, user, "practice.session.barge_in", "practice_session", session.id)
                await db.commit()
                await websocket.send_json({"type": "ai.interrupted", "payload": {"ok": True}})
            elif event_type == "end":
                session.status = "ended"
                session.ended_at = utcnow()
                report = await ensure_report(db, session, user)
                add_audit(db, user, "practice.session.websocket_end", "practice_session", session.id)
                await db.commit()
                await websocket.send_json({"type": "session.ended", "payload": ReportOut.model_validate(report).model_dump(mode="json")})
                await websocket.close()
                return
            else:
                await websocket.send_json({"type": "pong", "payload": {"received": event_type}})
    finally:
        if provider is not None:
            await provider.close()


async def _handle_turn(websocket: WebSocket, db: AsyncSession, user: User, session: PracticeSession, provider: RealtimeSession, pending_text: str | None, has_audio: bool) -> None:
    """Commit one buffered utterance and persist a single turn plus correction.

    Audio frames were already streamed to the provider via ``append_audio`` during
    ``audio.append`` events. Here we only commit the buffer, request one response,
    stream the resulting deltas, and write exactly one user turn and AI turn.
    """
    text = str(pending_text or "I want improve my English for interviews.")
    ai_text = "Good. Now add one specific result so your answer sounds stronger."
    audio_deltas: list[str] = []

    if has_audio:
        try:
            await provider.commit_audio()
            await provider.create_response()
            transcript_parts: list[str] = []
            text_parts: list[str] = []
            async for item in provider.events(timeout=30):
                item_type = item.get("type")
                if item_type == "response.audio_transcript.delta":
                    transcript_parts.append(str(item.get("delta", "")))
                elif item_type == "response.text.delta":
                    text_parts.append(str(item.get("delta", "")))
                elif item_type == "response.audio.delta":
                    audio_deltas.append(str(item.get("delta", "")))
            if text_parts:
                ai_text = "".join(text_parts)
            elif transcript_parts:
                ai_text = "".join(transcript_parts)
        except Exception:
            audio_deltas = []

    user_turn = ConversationTurn(
        session_id=session.id,
        turn_index=await next_turn_index(db, session.id),
        speaker="user",
        text=text,
        metadata_json={"source": "websocket", "audio_chunk": has_audio},
    )
    db.add(user_turn)
    await db.flush()
    db.add(TranscriptSegment(session_id=session.id, turn_id=user_turn.id, speaker="user", text=text, confidence=0.86))
    correction = await create_correction(db, user, session, user_turn)
    ai_turn = ConversationTurn(session_id=session.id, turn_index=await next_turn_index(db, session.id), speaker="ai", text=ai_text)
    db.add(ai_turn)
    db.add(TranscriptSegment(session_id=session.id, turn_id=ai_turn.id, speaker="ai", text=ai_text, confidence=1.0))
    await db.commit()

    await websocket.send_json({"type": "input.transcript.delta", "payload": {"text": text}})
    await websocket.send_json({"type": "ai.text.delta", "payload": {"text": ai_text}})
    emitted_audio = False
    for delta in audio_deltas:
        if delta:
            await websocket.send_json({"type": "ai.audio.delta", "payload": {"audio": delta}})
            emitted_audio = True
    if emitted_audio:
        await websocket.send_json({"type": "ai.audio.done", "payload": {"ok": True}})
    await websocket.send_json({"type": "correction.card", "payload": CorrectionOut.model_validate(correction).model_dump(mode="json")})


async def create_correction(db: AsyncSession, user: User, session: PracticeSession, turn: ConversationTurn) -> Correction:
    data = await BailianClient().chat_json(
        purpose="correction",
        messages=[{"role": "system", "content": "Return structured correction JSON."}, {"role": "user", "content": turn.text}],
    )
    errors = data.get("errors") or []
    first = errors[0] if errors else {}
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
    )
    db.add(correction)
    db.add(MistakeItem(user_id=user.id, correction_id=correction.id, category=correction.error_type, original=correction.original, corrected=correction.corrected, note=correction.explanation_zh))
    db.add(ModelCallLog(user_id=user.id, session_id=session.id, turn_id=turn.id, model_name=get_settings().aliyun_bailian_text_model, call_type="correction", status="success"))
    return correction
