from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai.bailian import BailianClient
from backend.app.core.config import get_settings
from backend.app.db.models import ConversationTurn, Correction, MistakeItem, ModelCallLog, PracticeSession, TranscriptSegment, User

DEFAULT_AI_TEXT = "Good. Now add one specific result so your answer sounds stronger."


async def _next_turn_index(db: AsyncSession, session_id: str) -> int:
    value = await db.scalar(select(func.max(ConversationTurn.turn_index)).where(ConversationTurn.session_id == session_id))
    return int(value or 0) + 1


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


async def create_practice_turn_exchange(
    db: AsyncSession,
    user: User,
    session: PracticeSession,
    *,
    text: str,
    source: str,
    ai_text: str = DEFAULT_AI_TEXT,
    audio_chunk: bool = False,
) -> tuple[ConversationTurn, ConversationTurn, Correction]:
    user_turn = ConversationTurn(
        session_id=session.id,
        turn_index=await _next_turn_index(db, session.id),
        speaker="user",
        text=text,
        metadata_json={"source": source, "audio_chunk": audio_chunk},
    )
    db.add(user_turn)
    await db.flush()
    db.add(TranscriptSegment(session_id=session.id, turn_id=user_turn.id, speaker="user", text=text, confidence=0.86))
    correction = await create_correction(db, user, session, user_turn)
    ai_turn = ConversationTurn(session_id=session.id, turn_index=await _next_turn_index(db, session.id), speaker="ai", text=ai_text, metadata_json={"source": source})
    db.add(ai_turn)
    await db.flush()
    db.add(TranscriptSegment(session_id=session.id, turn_id=ai_turn.id, speaker="ai", text=ai_text, confidence=1.0))
    return user_turn, ai_turn, correction
