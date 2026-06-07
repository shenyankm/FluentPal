import { expect, type Page, type Route, test } from "@playwright/test";

const adminUser = {
  id: "admin-demo",
  email: "admin@example.com",
  display_name: "Admin Reviewer",
  role: "admin",
  status: "active",
};

const recommendation = {
  source: "onboarding",
  headline: "Begin your first guided speaking session.",
  evidence_signature: "e2e-admin-recommendation",
  scenarios: [],
  phrase_drills: [],
  review_tasks: [],
};

function ok<T>(data: T) {
  return {
    code: 0,
    message: "ok",
    data,
    trace_id: "trace-e2e-admin",
  };
}

async function fulfillJson(route: Route, data: unknown) {
  await route.fulfill({
    contentType: "application/json",
    body: JSON.stringify(data),
  });
}

async function mockAdminBackend(page: Page) {
  const settingsPayloads: Array<Record<string, unknown>> = [];

  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const path = url.pathname;
    const method = request.method();

    if (method === "POST" && path === "/api/v1/auth/login") {
      await route.fulfill({
        contentType: "application/json",
        headers: {
          "Set-Cookie": "fluentpal_session=e2e-admin-cookie; Path=/; HttpOnly; SameSite=Lax",
        },
        body: JSON.stringify(ok({ authenticated: true })),
      });
      return;
    }

    if (method === "GET" && path === "/api/v1/me") {
      await fulfillJson(route, ok(adminUser));
      return;
    }

    if (method === "PATCH" && path === "/api/v1/me/settings") {
      settingsPayloads.push(JSON.parse(request.postData() ?? "{}") as Record<string, unknown>);
      await fulfillJson(route, ok({ saved: true }));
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

  return { settingsPayloads };
}

test("auth-admin-i18n smoke: admin signs in, opens admin, and saves Chinese settings", async ({
  page,
}) => {
  const { settingsPayloads } = await mockAdminBackend(page);

  await page.goto("/auth/login");
  await page.getByLabel("Email").fill(adminUser.email);
  await page.getByLabel("Password").fill("DemoPassword123!");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole("heading", { name: "Learning dashboard" })).toBeVisible();
  await expect(page.getByText(adminUser.display_name)).toBeVisible();

  await page.getByRole("link", { name: "Admin" }).click();
  await expect(page).toHaveURL(/\/admin$/);
  await expect(page.getByRole("heading", { name: "Admin overview" })).toBeVisible();
  await expect(page.getByText("Admin workbench")).toBeVisible();
  await expect(page.getByRole("link", { name: /Scenarios/ })).toBeVisible();

  await page.goto("/settings");
  await expect(page.getByRole("heading", { name: "Settings" })).toBeVisible();
  await page.getByLabel("Select language").last().click();
  await page.getByRole("option", { name: "Simplified Chinese" }).click();

  await expect(page.getByRole("heading", { name: "设置" })).toBeVisible();
  await page.getByRole("button", { name: "保存设置" }).click();
  await expect(page.getByText("设置已保存")).toBeVisible();

  expect(settingsPayloads).toHaveLength(1);
  expect(settingsPayloads[0]).toMatchObject({
    correction_mode: "after_turn",
    preferred_voice: "default_female",
    save_audio: true,
    ui_language: "zh-CN",
  });
});
