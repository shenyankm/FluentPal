import { expect, type Page, type Route, test } from "@playwright/test";

const now = "2026-06-07T03:00:00.000Z";

const learner = {
  id: "user-demo",
  email: "demo@example.com",
  display_name: "Demo Learner",
  role: "learner",
  status: "active",
};

const scenario = {
  id: "scenario-interview",
  category_id: null,
  slug: "behavioral-interview",
  title: "Behavioral interview",
  description: "Practice STAR answers with an HR interviewer.",
  level: "B1",
  ai_role: "HR interviewer",
  user_role: "candidate",
  goals: ["Answer behavioral questions", "Use STAR structure", "Reduce grammar errors"],
  opening_message: "Tell me about a time you solved a difficult problem.",
  is_active: true,
};

const session = {
  id: "e2e-session",
  user_id: learner.id,
  scenario_id: scenario.id,
  status: "active",
  level: "B1",
  duration_sec: 600,
  correction_mode: "after_turn",
  coach_voice: "default_female",
  ai_role: scenario.ai_role,
  user_role: scenario.user_role,
  learning_goals: scenario.goals,
  created_at: now,
  started_at: now,
  ended_at: null,
};

const report = {
  id: "e2e-report",
  session_id: session.id,
  status: "ready",
  overall_score: 82,
  cefr_estimate: "B1",
  dimension_scores: {
    pronunciation: 78,
    fluency: 81,
    grammar: 84,
    vocabulary: 80,
    interaction: 86,
  },
  summary_zh: "本次练习完成了核心表达路径。",
  summary_en: "You completed the practice flow and used a clearer interview answer.",
  strengths: ["Clear intent", "Good follow-up"],
  weaknesses: ["Minor grammar slips"],
  top_corrections: [],
  recommended_phrases: ["Let me give you a concrete example."],
  next_actions: ["Review corrected sentences"],
};

const recommendation = {
  source: "onboarding",
  headline: "Begin your first guided speaking session.",
  evidence_signature: "e2e-recommendation",
  scenarios: [],
  phrase_drills: [],
  review_tasks: [],
};

function ok<T>(data: T) {
  return {
    code: 0,
    message: "ok",
    data,
    trace_id: "trace-e2e",
  };
}

async function fulfillJson(route: Route, data: unknown) {
  await route.fulfill({
    contentType: "application/json",
    body: JSON.stringify(data),
  });
}

async function mockBackend(page: Page) {
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const path = url.pathname;
    const method = request.method();

    if (method === "POST" && path === "/api/v1/auth/login") {
      await route.fulfill({
        contentType: "application/json",
        headers: {
          "Set-Cookie": "fluentpal_session=e2e-session-cookie; Path=/; HttpOnly; SameSite=Lax",
        },
        body: JSON.stringify(ok({ authenticated: true })),
      });
      return;
    }

    if (method === "GET" && path === "/api/v1/me") {
      await fulfillJson(route, ok(learner));
      return;
    }

    if (method === "GET" && path === "/api/v1/scenarios") {
      await fulfillJson(route, ok([scenario]));
      return;
    }

    if (method === "POST" && path === "/api/v1/practice/sessions") {
      await fulfillJson(
        route,
        ok({
          session,
          ws_url: "ws://localhost:8000/ws/practice/e2e-session",
          client_session_token: "unused-by-cookie-auth",
        }),
      );
      return;
    }

    if (method === "PATCH" && path === "/api/v1/practice/sessions/e2e-session/end") {
      await fulfillJson(route, ok(report));
      return;
    }

    if (method === "GET" && path === "/api/v1/practice/sessions/e2e-session/report") {
      await fulfillJson(route, ok(report));
      return;
    }

    if (method === "GET" && path === "/api/v1/practice/sessions/e2e-session/turns") {
      await fulfillJson(
        route,
        ok([
          {
            id: "turn-user",
            session_id: session.id,
            turn_index: 1,
            speaker: "user",
            text: "I am working on improving my spoken English for interviews.",
            latency_ms: null,
            created_at: now,
          },
          {
            id: "turn-ai",
            session_id: session.id,
            turn_index: 2,
            speaker: "ai",
            text: "Good. Now add one specific result so your answer sounds stronger.",
            latency_ms: 320,
            created_at: now,
          },
        ]),
      );
      return;
    }

    if (method === "GET" && path === "/api/v1/practice/sessions/e2e-session/audio-assets") {
      await fulfillJson(route, ok([]));
      return;
    }

    if (method === "GET" && path === "/api/v1/history") {
      await fulfillJson(route, ok([]));
      return;
    }

    if (method === "GET" && path === "/api/v1/learning-path") {
      await fulfillJson(
        route,
        ok({
          learning_paths: [],
          review_tasks: [],
          daily_tasks: [],
        }),
      );
      return;
    }

    if (method === "GET" && path === "/api/v1/daily-tasks") {
      await fulfillJson(route, ok([]));
      return;
    }

    if (method === "GET" && path === "/api/v1/mistakes") {
      await fulfillJson(route, ok([]));
      return;
    }

    if (method === "GET" && path === "/api/v1/vocabulary") {
      await fulfillJson(route, ok([]));
      return;
    }

    if (method === "GET" && path === "/api/v1/recommendations") {
      await fulfillJson(route, ok(recommendation));
      return;
    }

    await route.fulfill({
      status: 404,
      contentType: "application/json",
      body: JSON.stringify({ detail: `Unhandled E2E API route: ${method} ${path}` }),
    });
  });
}

test("core-learning smoke: learner creates a session and reaches the report", async ({ page }) => {
  await mockBackend(page);

  await page.goto("/auth/login");
  await page.getByLabel("Email").fill(learner.email);
  await page.getByLabel("Password").fill("DemoPassword123!");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole("heading", { name: "Learning dashboard" })).toBeVisible();

  await page.getByRole("link", { name: "Practice" }).click();
  await expect(page).toHaveURL(/\/practice\/new$/);
  await expect(page.getByRole("heading", { name: "Practice setup" })).toBeVisible();
  await expect(page.getByRole("combobox", { name: "Scenario" })).toContainText(scenario.title);

  await page.getByRole("button", { name: "Start practice" }).click();
  await expect(page).toHaveURL(/\/practice\/e2e-session$/);
  await expect(page.getByRole("heading", { name: "Realtime practice room" })).toBeVisible();
  await expect(page.getByText("Interview: Tell me about yourself")).toBeVisible();

  await page.getByRole("button", { name: "Send turn" }).click();
  await expect(page.getByText("Good. Now add one specific result")).toBeVisible();
  await expect(page.getByText("want to improve")).toBeVisible();

  await page.getByRole("button", { name: "End", exact: true }).click();
  await expect(page).toHaveURL(/\/practice\/e2e-session\/report$/);
  await expect(page.getByRole("heading", { name: "Session report" })).toBeVisible();
  await expect(page.getByText("You completed the practice flow")).toBeVisible();
  await expect(page.getByText("Let me give you a concrete example.")).toBeVisible();
  await expect(page.getByText("Transcript", { exact: true })).toBeVisible();
});
