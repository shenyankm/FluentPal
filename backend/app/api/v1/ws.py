from typing import Any

import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai.bailian import BailianClient
from backend.app.ai.realtime import BailianRealtimeClient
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
            session.status = "active"
            session.started_at = session.started_at or utcnow()
            add_audit(db, user, "practice.session.websocket_start", "practice_session", session.id)
            await db.commit()
            await websocket.send_json({"type": "session.ready", "payload": {"session_id": session.id}})
            while True:
                event = await websocket.receive_json()
                event_type = event.get("type")
                payload = event.get("payload", {})
                if event_type == "audio.append":
                    text = str(payload.get("text") or "I want improve my English for interviews.")
                    ai_text = "Good. Now add one specific result so your answer sounds stronger."
                    realtime_events: list[dict[str, Any]] = []
                    audio_payload = payload.get("audio")
                    if isinstance(audio_payload, str) and audio_payload:
                        try:
                            realtime_events = await BailianRealtimeClient().single_turn(audio_payload)
                            transcript_delta = [str(item.get("delta", "")) for item in realtime_events if item.get("type") == "response.audio_transcript.delta"]
                            if transcript_delta:
                                ai_text = "".join(transcript_delta)
                        except Exception:
                            realtime_events = []
                    user_turn = ConversationTurn(
                        session_id=session.id,
                        turn_index=await next_turn_index(db, session.id),
                        speaker="user",
                        text=text,
                        metadata_json={"source": "websocket", "audio_chunk": bool(payload.get("audio"))},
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
                    for item in realtime_events:
                        if item.get("type") == "response.audio.delta":
                            await websocket.send_json({"type": "ai.audio.delta", "payload": {"audio": item.get("delta", "")}})
                    await websocket.send_json({"type": "correction.card", "payload": CorrectionOut.model_validate(correction).model_dump(mode="json")})
                elif event_type == "barge_in":
                    add_audit(db, user, "practice.session.barge_in", "practice_session", session.id)
                    await db.commit()
                    await websocket.send_json({"type": "ai.interrupted", "payload": {"ok": True}})
                elif event_type == "end":
                    session_id_for_log = session.id
                    try:
                        session.status = "ended"
                        session.ended_at = utcnow()
                        report = await ensure_report(db, session, user)
                        add_audit(db, user, "practice.session.websocket_end", "practice_session", session.id)
                        await db.commit()
                    except Exception as exc:
                        # Roll back the failed end attempt. The rollback reverts the
                        # uncommitted status/ended_at changes and expires the session
                        # instance, leaving it un-ended so the learner can retry "end".
                        await db.rollback()
                        # rollback() expires every instance in the session. Re-load the
                        # ones a retried "end" touches via async IO so the next attempt
                        # (and the logging below) never triggers a synchronous lazy load
                        # outside the async context.
                        await db.refresh(session)
                        await db.refresh(user)
                        logger.warning(
                            "practice.session.end_failed",
                            session_id=session_id_for_log,
                            error=type(exc).__name__,
                        )
                        await websocket.send_json({"type": "session.error", "payload": {"reason": "report_failed"}})
                        continue
                    await websocket.send_json({"type": "session.ended", "payload": ReportOut.model_validate(report).model_dump(mode="json")})
                    await websocket.close()
                    return
                else:
                    await websocket.send_json({"type": "pong", "payload": {"received": event_type}})
        except WebSocketDisconnect:
            return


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
