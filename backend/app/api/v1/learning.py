from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.ai.speech import SpeechAssessmentClient
from backend.app.api.deps import get_current_user
from backend.app.api.v1.common import add_audit, ensure_audio_owner, ensure_session_owner, envelope, scalars_all, serialize_many
from backend.app.db.models import AudioAsset, DailyTask, LearningPath, MistakeItem, PracticeSession, PronunciationAssessment, RecommendationSnapshot, ReviewTask, User, UserFeedback, VocabularyItem
from backend.app.db.session import get_db
from backend.app.schemas import APIEnvelope, FeedbackIn, PracticeSessionOut, PronunciationAssessmentOut, PronunciationIn, RecommendationsOut, VocabularyIn
from backend.app.services.pronunciation import fallback_assessment, parse_provider_response
from backend.app.services.recommendations import generate_snapshot
from backend.app.services.storage import StorageService

router = APIRouter()


@router.get("/history", response_model=APIEnvelope)
async def history(current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    sessions = await scalars_all(db, select(PracticeSession).where(PracticeSession.user_id == current_user.id).order_by(PracticeSession.created_at.desc()))
    return envelope(serialize_many(sessions, PracticeSessionOut))


@router.get("/mistakes", response_model=APIEnvelope)
async def mistakes(current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    items = await scalars_all(db, select(MistakeItem).where(MistakeItem.user_id == current_user.id).order_by(MistakeItem.created_at.desc()))
    return envelope([{"id": item.id, "category": item.category, "original": item.original, "corrected": item.corrected, "note": item.note, "status": item.status} for item in items])


@router.patch("/mistakes/{mistake_id}", response_model=APIEnvelope)
async def update_mistake(
    mistake_id: str, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)], status_value: str = Query(alias="status", default="reviewed")
) -> APIEnvelope:
    item = await db.get(MistakeItem, mistake_id)
    if item is None or item.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="mistake_not_found")
    item.status = status_value
    item.next_review_at = datetime.now(UTC) + timedelta(days=3)
    add_audit(db, current_user, "mistake.update", "mistake_item", item.id, {"status": item.status})
    await db.commit()
    return envelope({"id": item.id, "status": item.status})


@router.get("/vocabulary", response_model=APIEnvelope)
async def vocabulary(current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    items = await scalars_all(db, select(VocabularyItem).where(VocabularyItem.user_id == current_user.id).order_by(VocabularyItem.created_at.desc()))
    return envelope([{"id": item.id, "phrase": item.phrase, "translation": item.translation, "example_sentence": item.example_sentence, "mastery": item.mastery} for item in items])


@router.post("/vocabulary", response_model=APIEnvelope)
async def create_vocabulary(payload: VocabularyIn, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    item = VocabularyItem(user_id=current_user.id, **payload.model_dump())
    db.add(item)
    await db.flush()
    add_audit(db, current_user, "vocabulary.create", "vocabulary_item", item.id)
    await db.commit()
    return envelope({"id": item.id})


@router.patch("/vocabulary/{item_id}", response_model=APIEnvelope)
async def update_vocabulary(
    item_id: str, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)], mastery: int = Query(default=1, ge=0, le=5)
) -> APIEnvelope:
    item = await db.get(VocabularyItem, item_id)
    if item is None or item.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="vocabulary_not_found")
    item.mastery = mastery
    item.next_review_at = datetime.now(UTC) + timedelta(days=max(1, mastery + 1))
    add_audit(db, current_user, "vocabulary.update", "vocabulary_item", item.id, {"mastery": mastery})
    await db.commit()
    return envelope({"id": item.id, "mastery": item.mastery})


@router.get("/learning-path", response_model=APIEnvelope)
async def learning_path(current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    learning_paths = await scalars_all(db, select(LearningPath).where(LearningPath.user_id == current_user.id))
    review_tasks = await scalars_all(db, select(ReviewTask).where(ReviewTask.user_id == current_user.id))
    daily = await scalars_all(db, select(DailyTask).where(DailyTask.user_id == current_user.id))
    return envelope(
        {
            "learning_paths": [{"id": item.id, "title": item.title, "current_step": item.current_step, "plan": item.plan} for item in learning_paths],
            "review_tasks": [{"id": item.id, "title": item.title, "status": item.status, "task_type": item.task_type} for item in review_tasks],
            "daily_tasks": [{"id": item.id, "title": item.title, "status": item.status, "points": item.points} for item in daily],
        }
    )


@router.get("/daily-tasks", response_model=APIEnvelope)
async def daily_tasks(current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    tasks = await scalars_all(db, select(DailyTask).where(DailyTask.user_id == current_user.id))
    return envelope([{"id": task.id, "title": task.title, "status": task.status, "points": task.points} for task in tasks])


def _snapshot_payload(snapshot: RecommendationSnapshot) -> dict[str, object]:
    return RecommendationsOut(
        source=snapshot.source,
        signals=snapshot.signals,
        items=snapshot.items,
        generated_at=snapshot.created_at.isoformat() if snapshot.created_at else None,
    ).model_dump(mode="json")


@router.get("/recommendations", response_model=APIEnvelope)
async def recommendations(current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    snapshot = await db.scalar(select(RecommendationSnapshot).where(RecommendationSnapshot.user_id == current_user.id).order_by(RecommendationSnapshot.created_at.desc()))
    if snapshot is None:
        snapshot = await generate_snapshot(db, current_user)
        await db.commit()
    return envelope(_snapshot_payload(snapshot))


@router.post("/recommendations/refresh", response_model=APIEnvelope)
async def refresh_recommendations(current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    snapshot = await generate_snapshot(db, current_user)
    add_audit(db, current_user, "recommendation.refresh", "recommendation_snapshot", snapshot.id, {"source": snapshot.source})
    await db.commit()
    return envelope(_snapshot_payload(snapshot))


@router.post("/feedback", response_model=APIEnvelope)
async def feedback(payload: FeedbackIn, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    item = UserFeedback(
        user_id=current_user.id,
        session_id=payload.session_id,
        turn_id=payload.turn_id,
        feedback_type=payload.feedback_type,
        rating=payload.rating,
        comment=payload.comment,
        metadata_json=payload.metadata,
    )
    db.add(item)
    await db.flush()
    add_audit(db, current_user, "feedback.create", "user_feedback", item.id)
    await db.commit()
    return envelope({"id": item.id})


@router.post("/pronunciation/assess", response_model=APIEnvelope)
async def pronunciation_assess(payload: PronunciationIn, current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    if payload.session_id:
        await ensure_session_owner(db, payload.session_id, current_user)

    asset: AudioAsset | None = None
    if payload.audio_asset_id:
        asset = await ensure_audio_owner(db, payload.audio_asset_id, current_user)
        # When a session is also submitted, the asset must belong to that same
        # session. Otherwise an owned asset from session A could be attached to
        # session B's assessment and pollute B's pronunciation/report dimensions.
        # When no session is submitted, we keep the asset's own session linkage
        # (if any) untouched and allow the assessment.
        if payload.session_id and asset.session_id != payload.session_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="audio_asset_session_mismatch")

    source = "text"
    provider: str | None = None
    metrics: dict | None = None

    if asset is not None:
        client = SpeechAssessmentClient()
        if client.available:
            audio = StorageService().read_bytes(object_key=asset.object_key, provider=asset.storage_provider)
            # The caller explicitly requested this asset, so a missing/corrupt
            # object is a hard error: silently degrading to the text heuristic
            # would persist a "provider_fallback" record falsely tied to audio
            # evidence that was never read. Surface it as a 422 instead.
            if audio is None:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="audio_asset_unreadable")
            response = await client.assess_audio(audio=audio, reference_text=payload.reference_text)
            if response is not None:
                metrics = parse_provider_response(response, text=payload.text, reference_text=payload.reference_text)
                source = "provider"
                provider = client.settings.aliyun_bailian_asr_model

    if metrics is None:
        metrics = fallback_assessment(payload.text, reference_text=payload.reference_text, duration_sec=payload.duration_sec, pause_sec=payload.pause_sec)
        source = "provider_fallback" if asset is not None else "text"

    transcript = str(metrics.pop("transcript", payload.text))
    item = PronunciationAssessment(
        user_id=current_user.id,
        session_id=payload.session_id,
        audio_asset_id=asset.id if asset is not None else None,
        source=source,
        provider=provider,
        text=transcript or payload.text,
        reference_text=payload.reference_text,
        **metrics,
    )
    db.add(item)
    await db.flush()
    add_audit(db, current_user, "pronunciation.assess", "pronunciation_assessment", item.id, {"source": source})
    await db.commit()
    await db.refresh(item)
    return envelope(PronunciationAssessmentOut.model_validate(item).model_dump(mode="json"))


@router.get("/pronunciation/assessments", response_model=APIEnvelope)
async def list_pronunciation_assessments(current_user: Annotated[User, Depends(get_current_user)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    items = await scalars_all(
        db,
        select(PronunciationAssessment).where(PronunciationAssessment.user_id == current_user.id).order_by(PronunciationAssessment.created_at.desc()),
    )
    return envelope(serialize_many(items, PronunciationAssessmentOut))
