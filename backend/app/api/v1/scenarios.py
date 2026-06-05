from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.v1.common import envelope, scalar_first, scalars_all, serialize_many
from backend.app.db.models import Rubric, Scenario, ScenarioCategory, ScenarioPhrase
from backend.app.db.session import get_db
from backend.app.schemas import APIEnvelope, CategoryOut, PhraseOut, ScenarioOut

router = APIRouter()


@router.get("/scenario-categories", response_model=APIEnvelope)
async def list_categories(db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    categories = await scalars_all(db, select(ScenarioCategory).order_by(ScenarioCategory.sort_order))
    return envelope(serialize_many(categories, CategoryOut))


@router.get("/scenarios", response_model=APIEnvelope)
async def list_scenarios(
    db: Annotated[AsyncSession, Depends(get_db)], category: str | None = None, level: str | None = None, page: int = Query(default=1, ge=1), page_size: int = Query(default=20, ge=1, le=100)
) -> APIEnvelope:
    stmt = select(Scenario).where(Scenario.is_active.is_(True))
    if category:
        stmt = stmt.join(ScenarioCategory).where(ScenarioCategory.slug == category)
    if level:
        stmt = stmt.where(Scenario.level == level)
    stmt = stmt.order_by(Scenario.created_at).offset((page - 1) * page_size).limit(page_size)
    return envelope(serialize_many(await scalars_all(db, stmt), ScenarioOut))


@router.get("/scenarios/{scenario_id}", response_model=APIEnvelope)
async def get_scenario(scenario_id: str, db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    scenario = await db.get(Scenario, scenario_id)
    if scenario is None or not scenario.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="scenario_not_found")
    return envelope(ScenarioOut.model_validate(scenario).model_dump(mode="json"))


@router.get("/scenarios/{scenario_id}/phrases", response_model=APIEnvelope)
async def get_scenario_phrases(scenario_id: str, db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    phrases = await scalars_all(db, select(ScenarioPhrase).where(ScenarioPhrase.scenario_id == scenario_id))
    return envelope(serialize_many(phrases, PhraseOut))


@router.get("/scenarios/{scenario_id}/rubric", response_model=APIEnvelope)
async def get_scenario_rubric(scenario_id: str, db: Annotated[AsyncSession, Depends(get_db)]) -> APIEnvelope:
    rubric = await scalar_first(db, select(Rubric).where(Rubric.scenario_id == scenario_id, Rubric.is_active.is_(True)))
    return envelope(None if rubric is None else {"id": rubric.id, "title": rubric.title, "description": rubric.description})
