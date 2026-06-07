// @vitest-environment jsdom

import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ScenarioList } from "@/components/ScenarioList";
import { I18nProvider } from "@/i18n/provider";
import { scenarios } from "@/lib/api";
import type { Scenario } from "@/types/api";

const push = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push }),
}));

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    scenarios: vi.fn(),
  };
});

const mockScenarios = vi.mocked(scenarios);

const apiScenario: Scenario = {
  id: "scenario-1",
  category_id: null,
  slug: "salary-negotiation",
  title: "Salary Negotiation",
  description: "Negotiate a competitive offer.",
  level: "C1",
  ai_role: "hiring manager",
  user_role: "negotiator",
  goals: ["anchor the range", "stay confident", "close the deal"],
  opening_message: "Let's talk numbers.",
  is_active: true,
};

function renderList() {
  return render(
    <I18nProvider>
      <ScenarioList />
    </I18nProvider>,
  );
}

describe("ScenarioList", () => {
  afterEach(() => {
    cleanup();
    window.localStorage.clear();
    document.documentElement.lang = "en-US";
  });

  beforeEach(() => {
    push.mockReset();
    mockScenarios.mockReset();
  });

  it("renders the built-in demo scenario while the request is loading", () => {
    mockScenarios.mockImplementationOnce(() => new Promise(() => {}));

    renderList();

    // Fallback demo scenario is rendered immediately, before the API resolves.
    expect(screen.getByText("Behavioral Interview")).toBeTruthy();
    expect(screen.getByText("Practice STAR answers with an HR interviewer.")).toBeTruthy();
    // No error banner while still loading.
    expect(screen.queryByText("Using built-in demo scenarios")).toBeNull();
  });

  it("replaces the fallback with scenarios returned by the API", async () => {
    mockScenarios.mockResolvedValueOnce([apiScenario]);

    renderList();

    expect(await screen.findByText("Salary Negotiation")).toBeTruthy();
    expect(screen.getByText("Negotiate a competitive offer.")).toBeTruthy();
    expect(screen.getByText("C1")).toBeTruthy();
    // The demo fallback should no longer be on screen once live data arrives.
    expect(screen.queryByText("Behavioral Interview")).toBeNull();
    // No error banner on a successful load.
    expect(screen.queryByText("Using built-in demo scenarios")).toBeNull();
  });

  it("shows an error banner and keeps the demo scenario when the API fails", async () => {
    mockScenarios.mockRejectedValueOnce(new Error("network down"));

    renderList();

    // The API error message surfaces in the alert banner.
    expect(await screen.findByText("network down")).toBeTruthy();
    // Demo fallback remains usable.
    expect(screen.getByText("Behavioral Interview")).toBeTruthy();
  });

  it("falls back to a translated message for non-Error failures", async () => {
    mockScenarios.mockRejectedValueOnce("offline");

    renderList();

    expect(await screen.findByText("Using built-in demo scenarios")).toBeTruthy();
    expect(screen.getByText("Behavioral Interview")).toBeTruthy();
  });
});
