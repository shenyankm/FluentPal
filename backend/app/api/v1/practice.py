from pathlib import Path
from typing import Annotated, cast

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai.bailian import BailianClient
from backend.app.api.deps import get_current_user
from backend.app.api.v1.common import add_audit, ensure_audio_owner, ensure_session_owner, envelope, next_turn_index, scalar_first, scalars_all, serialize_many
from backend.app.core.config import get_settings
from backend.app.core.security import create_access_token
from backend.app.db.models import AudioAsset, ConversationTurn, Correction, PracticeSession, Scenario, SessionReport, TranscriptSegment, User, VocabularyItem, utcnow
from backend.app.db.session import get_db
from backend.app.schemas import (
    APIEnvelope,
    AudioAssetOut,
    CorrectionOut,
    CreateSessionOut,
    PracticeSessionIn,
    PracticeSessionOut,
    PracticeTurnOut,
    RealtimeTokenOut,
    ReportOut,
    TurnIn,
    TurnOut,
)
from backend.app.services.practice_turns import create_practice_turn_exchange
from backend.app.services.storage import StorageService

router = APIRouter()


@router.post("/practice/sessions", response_model=APIEnvelope)
async def create_practice_session(payload: PracticeSessionIn, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    if await db.get(Scenario, payload.scenario_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="scenario_not_found")
    session = PracticeSession(user_id=current_user.id, status="ready", **payload.model_dump())
    db.add(session)
    await db.flush()
    add_audit(db, current_user, "practice.session.create", "practice_session", session.id)
    await db.commit()
    data = CreateSessionOut(session=PracticeSessionOut.model_validate(session), ws_url=f"/ws/practice/{session.id}", client_session_token=create_access_token(current_user.id, current_user.role))
    return envelope(data.model_dump(mode="json"))


@router.post("/realtime/token", response_model=APIEnvelope)
async def create_realtime_token(current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)], session_id: str | None = None) -> APIEnvelope:
    if session_id:
        await ensure_session_owner(db, session_id, current_user)
    settings = get_settings()
    data = RealtimeTokenOut(client_session_token=create_access_token(current_user.id, current_user.role), expires_in_sec=settings.access_token_expire_minutes * 60, ws_base_url="/ws/practice")
    return envelope(data.model_dump(mode="json"))


@router.get("/practice/sessions/{session_id}", response_model=APIEnvelope)
async def get_practice_session(session_id: str, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    session = await ensure_session_owner(db, session_id, current_user)
    return envelope(PracticeSessionOut.model_validate(session).model_dump(mode="json"))


@router.post("/practice/sessions/{session_id}/audio-assets", response_model=APIEnvelope)
async def upload_session_audio(
    session_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    file: Annotated[UploadFile, File()],
    duration_sec: Annotated[float | None, Form()] = None,
) -> APIEnvelope:
    session = await ensure_session_owner(db, session_id, current_user)
    content = await file.read()
    if len(content) > get_settings().max_upload_size_mb * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="audio_too_large")
    stored = StorageService().save_bytes(content=content, suffix=Path(file.filename or "audio.webm").suffix or ".webm")
    asset = AudioAsset(
        user_id=current_user.id,
        session_id=session.id,
        storage_provider=stored["provider"],
        object_key=stored["object_key"],
        signed_url=stored["signed_url"],
        duration_sec=duration_sec,
        mime_type=file.content_type or "audio/webm",
    )
    db.add(asset)
    await db.flush()
    add_audit(db, current_user, "audio_asset.upload", "audio_asset", asset.id, {"session_id": session.id})
    await db.commit()
    return envelope(AudioAssetOut.model_validate(asset).model_dump(mode="json"))


@router.get("/practice/sessions/{session_id}/audio-assets", response_model=APIEnvelope)
async def list_session_audio_assets(session_id: str, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    session = await ensure_session_owner(db, session_id, current_user)
    assets = await scalars_all(db, select(AudioAsset).where(AudioAsset.session_id == session.id).order_by(AudioAsset.created_at.desc()))
    for asset in assets:
        asset.signed_url = StorageService().signed_url(asset.object_key, asset.storage_provider)
    await db.commit()
    return envelope(serialize_many(assets, AudioAssetOut))


@router.get("/audio-assets/{asset_id}", response_model=APIEnvelope)
async def get_audio_asset(asset_id: str, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    asset = await ensure_audio_owner(db, asset_id, current_user)
    asset.signed_url = StorageService().signed_url(asset.object_key, asset.storage_provider)
    await db.commit()
    return envelope(AudioAssetOut.model_validate(asset).model_dump(mode="json"))


@router.patch("/practice/sessions/{session_id}/end", response_model=APIEnvelope)
async def end_practice_session(session_id: str, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    session = await ensure_session_owner(db, session_id, current_user)
    session.status = "ended"
    session.ended_at = utcnow()
    report = await ensure_report(db, session, current_user)
    add_audit(db, current_user, "practice.session.end", "practice_session", session.id)
    await db.commit()
    return envelope(ReportOut.model_validate(report).model_dump(mode="json"))


@router.get("/practice/sessions/{session_id}/turns", response_model=APIEnvelope)
async def list_turns(session_id: str, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    await ensure_session_owner(db, session_id, current_user)
    turns = await scalars_all(db, select(ConversationTurn).where(ConversationTurn.session_id == session_id).order_by(ConversationTurn.turn_index))
    return envelope(serialize_many(turns, TurnOut))


@router.post("/practice/sessions/{session_id}/turns", response_model=APIEnvelope)
async def create_manual_turn(session_id: str, payload: TurnIn, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    session = await ensure_session_owner(db, session_id, current_user)
    text = payload.text.strip()
    if payload.speaker != "user" or not text:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid_manual_turn")
    session.status = "active"
    session.started_at = session.started_at or utcnow()
    user_turn, ai_turn, correction = await create_practice_turn_exchange(db, current_user, session, text=text, source="manual_text")
    add_audit(db, current_user, "practice.turn.manual_text", "practice_session", session.id, {"turn_id": user_turn.id})
    await db.commit()
    data = PracticeTurnOut(user_turn=TurnOut.model_validate(user_turn), ai_turn=TurnOut.model_validate(ai_turn), correction=CorrectionOut.model_validate(correction))
    return envelope(data.model_dump(mode="json"))


@router.get("/practice/sessions/{session_id}/transcripts", response_model=APIEnvelope)
async def list_transcripts(session_id: str, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    await ensure_session_owner(db, session_id, current_user)
    segments = await scalars_all(db, select(TranscriptSegment).where(TranscriptSegment.session_id == session_id).order_by(TranscriptSegment.created_at))
    return envelope([{"id": item.id, "speaker": item.speaker, "text": item.text, "start_ms": item.start_ms, "end_ms": item.end_ms, "confidence": item.confidence} for item in segments])


@router.post("/practice/sessions/{session_id}/hint", response_model=APIEnvelope)
async def get_hint(session_id: str, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    await ensure_session_owner(db, session_id, current_user)
    return envelope({"hint": "Try starting with: Let me give you a concrete example."})


@router.post("/practice/sessions/{session_id}/regenerate", response_model=APIEnvelope)
async def regenerate_reply(session_id: str, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    await ensure_session_owner(db, session_id, current_user)
    turn = ConversationTurn(session_id=session_id, turn_index=await next_turn_index(db, session_id), speaker="ai", text="Let's try that again. Could you answer with one specific example?")
    db.add(turn)
    await db.commit()
    return envelope(TurnOut.model_validate(turn).model_dump(mode="json"))


@router.get("/practice/sessions/{session_id}/report", response_model=APIEnvelope)
async def get_report(session_id: str, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    session = await ensure_session_owner(db, session_id, current_user)
    report = await ensure_report(db, session, current_user)
    await db.commit()
    return envelope(ReportOut.model_validate(report).model_dump(mode="json"))


async def ensure_report(db: AsyncSession, session: PracticeSession, user: User) -> SessionReport:
    existing = await scalar_first(db, select(SessionReport).where(SessionReport.session_id == session.id))
    if existing:
        return cast(SessionReport, existing)
    turns = await scalars_all(db, select(ConversationTurn).where(ConversationTurn.session_id == session.id).order_by(ConversationTurn.turn_index))
    transcript = "\n".join(f"{turn.speaker}: {turn.text}" for turn in turns)
    report_json = await BailianClient().chat_json(
        purpose="report",
        messages=[{"role": "system", "content": "Return a JSON English speaking practice report."}, {"role": "user", "content": transcript or "No transcript available."}],
    )
    corrections = await scalars_all(db, select(Correction).where(Correction.session_id == session.id).order_by(Correction.created_at.desc()))
    top_corrections = report_json.get("top_corrections") or [
        {
            "error_type": correction.error_type,
            "severity": correction.severity,
            "original": correction.original,
            "corrected": correction.corrected,
            "better_expression": correction.better_expression,
            "explanation_zh": correction.explanation_zh,
            "practice_sentence": correction.practice_sentence,
        }
        for correction in corrections[:5]
    ]
    report = SessionReport(
        user_id=user.id,
        session_id=session.id,
        overall_score=float(report_json.get("overall_score", 78)),
        cefr_estimate=str(report_json.get("cefr_estimate", "B1")),
        dimension_scores=report_json.get("dimension_scores", {}),
        summary_zh=str(report_json.get("summary_zh", "")),
        summary_en=str(report_json.get("summary_en", "")),
        strengths=report_json.get("strengths", []),
        weaknesses=report_json.get("weaknesses", []),
        top_corrections=top_corrections,
        recommended_phrases=report_json.get("recommended_phrases", []),
        next_actions=report_json.get("next_actions", []),
    )
    db.add(report)
    for phrase in report.recommended_phrases[:3]:
        db.add(VocabularyItem(user_id=user.id, phrase=phrase, example_sentence=phrase))
    return report
