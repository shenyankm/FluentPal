from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.security import hash_password
from backend.app.db.models import (
    DailyTask,
    LearningPath,
    ModelConfig,
    PromptVersion,
    Rubric,
    RubricDimension,
    Scenario,
    ScenarioCategory,
    ScenarioPhrase,
    User,
    UserProfile,
    UserSettings,
)


async def seed_database(db: AsyncSession) -> None:
    if await db.scalar(select(User.id).where(User.email == "demo@example.com")):
        return

    demo = User(email="demo@example.com", password_hash=hash_password("DemoPassword123!"), display_name="Demo Learner", role="user")
    admin = User(email="admin@example.com", password_hash=hash_password("AdminPassword123!"), display_name="Admin", role="admin")
    db.add_all([demo, admin])
    await db.flush()
    db.add_all(
        [
            UserProfile(user_id=demo.id, target_level="B1", goals=["interview", "meeting"], daily_minutes_goal=20),
            UserSettings(user_id=demo.id),
            UserProfile(user_id=admin.id, target_level="C1", goals=["admin"], daily_minutes_goal=10),
            UserSettings(user_id=admin.id),
        ]
    )

    categories = [
        ScenarioCategory(slug="interview", title="Interview", description="Job interview speaking practice", sort_order=1),
        ScenarioCategory(slug="restaurant", title="Restaurant", description="Ordering and service conversations", sort_order=2),
        ScenarioCategory(slug="meeting", title="Meeting", description="Work meeting and presentation practice", sort_order=3),
        ScenarioCategory(slug="travel", title="Travel", description="Airport, hotel, and travel support", sort_order=4),
    ]
    db.add_all(categories)
    await db.flush()

    scenarios = [
        Scenario(
            category_id=categories[0].id,
            slug="behavioral-interview",
            title="Behavioral Interview",
            description="Practice STAR answers with an HR interviewer.",
            level="B1",
            ai_role="HR interviewer",
            user_role="candidate",
            goals=["answer behavioral questions", "use STAR structure", "reduce grammar errors"],
            opening_message="Tell me about a time you solved a difficult problem.",
        ),
        Scenario(
            category_id=categories[1].id,
            slug="restaurant-order",
            title="Ordering at a Restaurant",
            description="Practice ordering food, asking questions, and handling mistakes.",
            level="A2",
            ai_role="restaurant server",
            user_role="customer",
            goals=["order politely", "ask about ingredients", "confirm changes"],
            opening_message="Welcome. Are you ready to order?",
        ),
        Scenario(
            category_id=categories[2].id,
            slug="project-meeting",
            title="Project Meeting",
            description="Practice updates, blockers, and clarification questions.",
            level="B2",
            ai_role="project manager",
            user_role="team member",
            goals=["summarize progress", "ask clarifying questions", "sound professional"],
            opening_message="Could you give us a quick update on your progress?",
        ),
    ]
    db.add_all(scenarios)
    await db.flush()

    for scenario in scenarios:
        db.add(Rubric(scenario_id=scenario.id, title=f"{scenario.title} Rubric", description="Scores pronunciation, fluency, grammar, vocabulary, interaction, and task completion."))
        db.add_all(
            [
                ScenarioPhrase(
                    scenario_id=scenario.id, text="Let me give you a concrete example.", translation="让我给你一个具体例子。", usage_note="Useful when structuring an answer.", tags=["structure"]
                ),
                ScenarioPhrase(
                    scenario_id=scenario.id,
                    text="Could you clarify what you mean by that?",
                    translation="你能澄清一下你的意思吗？",
                    usage_note="Useful when asking follow-up questions.",
                    tags=["clarification"],
                ),
            ]
        )
    await db.flush()
    rubrics = list((await db.execute(select(Rubric))).scalars().all())
    for rubric in rubrics:
        for name, weight in [("pronunciation", 0.30), ("fluency", 0.20), ("grammar", 0.20), ("vocabulary", 0.15), ("interaction", 0.15)]:
            db.add(RubricDimension(rubric_id=rubric.id, name=name, weight=weight))

    db.add_all(
        [
            PromptVersion(name="Realtime Coach", prompt_type="realtime_coach", content="You are an English speaking coach. Stay in scenario and keep replies concise."),
            PromptVersion(name="Turn Correction", prompt_type="correction", content="Return structured JSON with errors, better expressions, and practice sentences."),
            PromptVersion(name="Session Report", prompt_type="report", content="Return structured JSON with scores, strengths, weaknesses, corrections, and next actions."),
            ModelConfig(capability="realtime", model_name="qwen3.5-omni-flash-realtime"),
            ModelConfig(capability="correction", model_name="qwen-plus"),
            ModelConfig(capability="report", model_name="qwen-plus"),
            LearningPath(
                user_id=demo.id,
                title="Interview Confidence Path",
                plan=[
                    {"step": 1, "title": "Practice introductions", "status": "active"},
                    {"step": 2, "title": "Answer STAR questions", "status": "locked"},
                    {"step": 3, "title": "Review corrections", "status": "locked"},
                ],
            ),
            DailyTask(user_id=demo.id, title="Complete one interview practice", task_type="practice", points=20),
            DailyTask(user_id=demo.id, title="Review three corrected sentences", task_type="review", points=10),
        ]
    )
    await db.commit()
