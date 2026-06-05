from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.deps import require_admin
from backend.app.api.v1.common import add_audit, count_rows, envelope, scalar_first, scalars_all, serialize_many
from backend.app.db.models import AudioAsset, AuditLog, Correction, ModelCallLog, ModelConfig, PracticeSession, PromptVersion, Rubric, Scenario, ScenarioPhrase, SessionReport, User
from backend.app.db.session import get_db
from backend.app.schemas import APIEnvelope, PhraseIn, PhraseOut, PracticeSessionOut, PromptIn, RubricIn, ScenarioIn, ScenarioOut, UserOut

router = APIRouter()


@router.get("/admin/scenarios", response_model=APIEnvelope)
async def admin_scenarios(_: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    return envelope(serialize_many(await scalars_all(db, select(Scenario)), ScenarioOut))


@router.post("/admin/scenarios", response_model=APIEnvelope)
async def admin_create_scenario(payload: ScenarioIn, admin: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    item = Scenario(**payload.model_dump())
    db.add(item)
    await db.flush()
    add_audit(db, admin, "admin.scenario.create", "scenario", item.id)
    await db.commit()
    return envelope(ScenarioOut.model_validate(item).model_dump(mode="json"))


@router.patch("/admin/scenarios/{item_id}", response_model=APIEnvelope)
async def admin_update_scenario(item_id: str, payload: ScenarioIn, admin: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    item = await db.get(Scenario, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="not_found")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    add_audit(db, admin, "admin.scenario.update", "scenario", item.id)
    await db.commit()
    return envelope(ScenarioOut.model_validate(item).model_dump(mode="json"))


@router.delete("/admin/scenarios/{item_id}", response_model=APIEnvelope)
async def admin_delete_scenario(item_id: str, admin: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    item = await db.get(Scenario, item_id)
    if item:
        item.is_active = False
        add_audit(db, admin, "admin.scenario.archive", "scenario", item.id)
        await db.commit()
    return envelope({"id": item_id, "deleted": True})


@router.get("/admin/prompts", response_model=APIEnvelope)
async def admin_prompts(_: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    items = await scalars_all(db, select(PromptVersion))
    return envelope([{"id": item.id, "name": item.name, "prompt_type": item.prompt_type, "version": item.version, "content": item.content, "is_active": item.is_active} for item in items])


@router.post("/admin/prompts", response_model=APIEnvelope)
async def admin_create_prompt(payload: PromptIn, admin: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    item = PromptVersion(**payload.model_dump())
    db.add(item)
    await db.flush()
    add_audit(db, admin, "admin.prompt.create", "prompt_version", item.id)
    await db.commit()
    return envelope({"id": item.id})


@router.patch("/admin/prompts/{item_id}", response_model=APIEnvelope)
async def admin_update_prompt(item_id: str, payload: PromptIn, admin: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    item = await db.get(PromptVersion, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="not_found")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    add_audit(db, admin, "admin.prompt.update", "prompt_version", item.id)
    await db.commit()
    return envelope({"id": item.id})


@router.delete("/admin/prompts/{item_id}", response_model=APIEnvelope)
async def admin_delete_prompt(item_id: str, admin: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    item = await db.get(PromptVersion, item_id)
    if item:
        item.is_active = False
        add_audit(db, admin, "admin.prompt.archive", "prompt_version", item.id)
        await db.commit()
    return envelope({"id": item_id, "deleted": True})


@router.get("/admin/rubrics", response_model=APIEnvelope)
async def admin_rubrics(_: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    items = await scalars_all(db, select(Rubric))
    return envelope([{"id": item.id, "scenario_id": item.scenario_id, "title": item.title, "description": item.description, "is_active": item.is_active} for item in items])


@router.post("/admin/rubrics", response_model=APIEnvelope)
async def admin_create_rubric(payload: RubricIn, admin: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    item = Rubric(**payload.model_dump())
    db.add(item)
    await db.flush()
    add_audit(db, admin, "admin.rubric.create", "rubric", item.id)
    await db.commit()
    return envelope({"id": item.id})


@router.patch("/admin/rubrics/{item_id}", response_model=APIEnvelope)
async def admin_update_rubric(item_id: str, payload: RubricIn, admin: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    item = await db.get(Rubric, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="not_found")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    add_audit(db, admin, "admin.rubric.update", "rubric", item.id)
    await db.commit()
    return envelope({"id": item.id})


@router.delete("/admin/rubrics/{item_id}", response_model=APIEnvelope)
async def admin_delete_rubric(item_id: str, admin: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    item = await db.get(Rubric, item_id)
    if item:
        item.is_active = False
        add_audit(db, admin, "admin.rubric.archive", "rubric", item.id)
        await db.commit()
    return envelope({"id": item_id, "deleted": True})


@router.get("/admin/phrases", response_model=APIEnvelope)
async def admin_phrases(_: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    return envelope(serialize_many(await scalars_all(db, select(ScenarioPhrase)), PhraseOut))


@router.post("/admin/phrases", response_model=APIEnvelope)
async def admin_create_phrase(payload: PhraseIn, admin: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    item = ScenarioPhrase(**payload.model_dump())
    db.add(item)
    await db.flush()
    add_audit(db, admin, "admin.phrase.create", "scenario_phrase", item.id)
    await db.commit()
    return envelope({"id": item.id})


@router.patch("/admin/phrases/{item_id}", response_model=APIEnvelope)
async def admin_update_phrase(item_id: str, payload: PhraseIn, admin: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    item = await db.get(ScenarioPhrase, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="not_found")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    add_audit(db, admin, "admin.phrase.update", "scenario_phrase", item.id)
    await db.commit()
    return envelope({"id": item.id})


@router.delete("/admin/phrases/{item_id}", response_model=APIEnvelope)
async def admin_delete_phrase(item_id: str, admin: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    item = await db.get(ScenarioPhrase, item_id)
    if item:
        add_audit(db, admin, "admin.phrase.delete", "scenario_phrase", item.id)
        await db.delete(item)
        await db.commit()
    return envelope({"id": item_id, "deleted": True})


@router.get("/admin/users", response_model=APIEnvelope)
async def admin_users(_: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    return envelope(serialize_many(await scalars_all(db, select(User)), UserOut))


@router.patch("/admin/users/{user_id}", response_model=APIEnvelope)
async def admin_update_user(
    user_id: str, admin: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)], status_value: str = Query(alias="status", default="active")
) -> APIEnvelope:
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="not_found")
    user.status = status_value
    add_audit(db, admin, "admin.user.update", "user", user.id, {"status": status_value})
    await db.commit()
    return envelope(UserOut.model_validate(user).model_dump(mode="json"))


@router.get("/admin/sessions", response_model=APIEnvelope)
async def admin_sessions(_: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    sessions = await scalars_all(db, select(PracticeSession).order_by(PracticeSession.created_at.desc()))
    return envelope(serialize_many(sessions, PracticeSessionOut))


@router.get("/admin/model-logs", response_model=APIEnvelope)
async def admin_model_logs(_: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    logs = await scalars_all(db, select(ModelCallLog).order_by(ModelCallLog.created_at.desc()).limit(100))
    return envelope([{"id": log.id, "provider": log.provider, "model_name": log.model_name, "call_type": log.call_type, "status": log.status, "latency_ms": log.latency_ms} for log in logs])


@router.get("/admin/analytics", response_model=APIEnvelope)
async def admin_analytics(_: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    return envelope(
        {
            "users": await count_rows(db, User),
            "sessions": await count_rows(db, PracticeSession),
            "completed_sessions": await count_rows(db, PracticeSession, PracticeSession.status == "ended"),
            "corrections": await count_rows(db, Correction),
            "reports": await count_rows(db, SessionReport),
            "audio_assets": await count_rows(db, AudioAsset),
            "audit_logs": await count_rows(db, AuditLog),
        }
    )


@router.get("/admin/settings", response_model=APIEnvelope)
async def admin_settings(_: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    configs = await scalars_all(db, select(ModelConfig))
    return envelope([{"id": item.id, "capability": item.capability, "provider": item.provider, "model_name": item.model_name, "enabled": item.enabled} for item in configs])


@router.patch("/admin/settings", response_model=APIEnvelope)
async def admin_patch_settings(admin: Annotated[User, Depends(require_admin)], db: Annotated[AsyncSession, Depends(get_db)], capability: str, model_name: str) -> APIEnvelope:
    config = await scalar_first(db, select(ModelConfig).where(ModelConfig.capability == capability))
    if config is None:
        config = ModelConfig(capability=capability, model_name=model_name)
        db.add(config)
        await db.flush()
    else:
        config.model_name = model_name
    add_audit(db, admin, "admin.model_config.update", "model_config", config.id, {"capability": capability})
    await db.commit()
    return envelope({"capability": capability, "model_name": model_name})
