from pydantic import BaseModel, ConfigDict, Field


class ScenarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    category_id: str | None
    slug: str
    title: str
    description: str
    level: str
    ai_role: str
    user_role: str
    goals: list[str]
    opening_message: str
    is_active: bool


class ScenarioIn(BaseModel):
    category_id: str | None = None
    slug: str
    title: str
    description: str
    level: str = "B1"
    ai_role: str = "English coach"
    user_role: str = "learner"
    goals: list[str] = Field(default_factory=list)
    opening_message: str = ""
    is_active: bool = True


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    title: str
    description: str
    sort_order: int


class PhraseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    scenario_id: str
    text: str
    translation: str
    usage_note: str
    tags: list[str]


class PhraseIn(BaseModel):
    scenario_id: str
    text: str
    translation: str = ""
    usage_note: str = ""
    tags: list[str] = Field(default_factory=list)


class PromptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    prompt_type: str
    version: int
    content: str
    is_active: bool


class PromptIn(BaseModel):
    name: str
    prompt_type: str
    version: int = 1
    content: str
    is_active: bool = True


class RubricOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    scenario_id: str | None
    title: str
    description: str
    is_active: bool


class RubricIn(BaseModel):
    scenario_id: str | None = None
    title: str
    description: str = ""
    is_active: bool = True
