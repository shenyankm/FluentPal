// @vitest-environment jsdom

import { cleanup, render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ScenarioDetail } from "@/components/ScenarioDetail";
import { I18nProvider } from "@/i18n/provider";
import { scenario, scenarioPhrases, scenarioRubric } from "@/lib/api";

vi.mock("next/link", () => ({
  default: ({ children, href }: { children: ReactNode; href: string }) => (
    <a href={href}>{children}</a>
  ),
}));

vi.mock("@/lib/api", () => ({
  scenario: vi.fn(),
  scenarioPhrases: vi.fn(),
  scenarioRubric: vi.fn(),
}));

const mockScenario = vi.mocked(scenario);
const mockPhrases = vi.mocked(scenarioPhrases);
const mockRubric = vi.mocked(scenarioRubric);

const scenarioFixture = {
  id: "scenario-1",
  category_id: null,
  slug: "behavioral-interview",
  title: "Behavioral Interview",
  description: "Practice STAR answers.",
  level: "B1",
  ai_role: "HR interviewer",
  user_role: "candidate",
  goals: ["answer behavioral questions", "use STAR structure"],
  opening_message: "Tell me about yourself.",
  is_active: true,
};

function renderDetail(id = "scenario-1") {
  return render(
    <I18nProvider>
      <ScenarioDetail scenarioId={id} />
    </I18nProvider>,
  );
}

describe("ScenarioDetail", () => {
  afterEach(() => {
    cleanup();
  });

  beforeEach(() => {
    mockScenario.mockReset();
    mockPhrases.mockReset();
    mockRubric.mockReset();
  });

  it("shows a loading state during the initial request", () => {
    mockScenario.mockImplementationOnce(() => new Promise(() => {}));
    mockPhrases.mockResolvedValue([]);
    mockRubric.mockResolvedValue(null);

    renderDetail();

    expect(screen.getByTestId("scenario-detail-loading")).toBeTruthy();
  });

  it("renders scenario goals, phrases, rubric, and a start-practice link without a non-native button error", async () => {
    const consoleError = vi.spyOn(console, "error").mockImplementation(() => {});
    mockScenario.mockResolvedValueOnce(scenarioFixture);
    mockPhrases.mockResolvedValueOnce([
      {
        id: "phrase-1",
        scenario_id: "scenario-1",
        text: "Could you elaborate?",
        translation: "你能详细说说吗？",
        usage_note: "Follow-up",
        tags: ["follow-up"],
      },
    ]);
    mockRubric.mockResolvedValueOnce({
      id: "rubric-1",
      title: "Interview rubric",
      description: "Scores STAR structure.",
    });

    renderDetail();

    expect(await screen.findByText("Behavioral Interview")).toBeTruthy();
    expect(screen.getByText("use STAR structure")).toBeTruthy();
    expect(screen.getByText("Tell me about yourself.")).toBeTruthy();
    expect(screen.getByText("Could you elaborate?")).toBeTruthy();
    expect(screen.getByText("Interview rubric")).toBeTruthy();

    const startLink = screen.getByRole("link", { name: /start practice/i });
    expect(startLink.getAttribute("href")).toBe("/practice/new?scenario=scenario-1");

    const nonNativeButtonError = consoleError.mock.calls.some((args) =>
      args.some((arg) => typeof arg === "string" && arg.includes("expected a native <button>")),
    );
    expect(nonNativeButtonError).toBe(false);

    consoleError.mockRestore();
  });

  it("shows a not-found state for missing scenarios", async () => {
    mockScenario.mockRejectedValueOnce(new Error("scenario_not_found"));
    mockPhrases.mockResolvedValue([]);
    mockRubric.mockResolvedValue(null);

    renderDetail("missing");

    expect(await screen.findByText("Scenario not found")).toBeTruthy();
    expect(screen.getByRole("link", { name: /back to library/i }).getAttribute("href")).toBe(
      "/scenarios",
    );
  });

  it("shows an error state when the request fails for another reason", async () => {
    mockScenario.mockRejectedValueOnce(new Error("Unauthorized"));
    mockPhrases.mockResolvedValue([]);
    mockRubric.mockResolvedValue(null);

    renderDetail();

    expect(await screen.findByText(/could not load this scenario/i)).toBeTruthy();
  });
});
