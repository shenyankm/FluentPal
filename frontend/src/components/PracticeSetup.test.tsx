// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { PracticeSetup } from "@/components/PracticeSetup";
import { I18nProvider } from "@/i18n/provider";
import { createSession, scenarios } from "@/lib/api";
import type { Scenario } from "@/types/api";

const push = vi.fn();
let searchParams = new URLSearchParams();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push }),
  useSearchParams: () => searchParams,
}));

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    scenarios: vi.fn(),
    createSession: vi.fn(),
  };
});

const mockScenarios = vi.mocked(scenarios);
const mockCreateSession = vi.mocked(createSession);

const scenario: Scenario = {
  id: "scenario-1",
  category_id: null,
  slug: "behavioral-interview",
  title: "Behavioral Interview",
  description: "Practice STAR answers.",
  level: "B2",
  ai_role: "HR interviewer",
  user_role: "candidate",
  goals: ["answer behavioral questions"],
  opening_message: "Tell me about yourself.",
  is_active: true,
};

function renderSetup() {
  return render(
    <I18nProvider>
      <PracticeSetup />
    </I18nProvider>,
  );
}

describe("PracticeSetup", () => {
  afterEach(() => {
    cleanup();
    window.localStorage.clear();
    document.documentElement.lang = "en-US";
  });

  beforeEach(() => {
    push.mockReset();
    mockScenarios.mockReset();
    mockCreateSession.mockReset();
    searchParams = new URLSearchParams();
  });

  it("creates a configured backend session and opens its practice room", async () => {
    mockScenarios.mockResolvedValueOnce([scenario]);
    mockCreateSession.mockResolvedValueOnce({
      session: { id: "session-9" } as never,
      ws_url: "/ws/practice/session-9",
      client_session_token: "token",
    });

    renderSetup();

    const role = (await screen.findByLabelText("Your role")) as HTMLInputElement;
    await waitFor(() => expect(role.value).toBe("candidate"));

    fireEvent.change(role, { target: { value: "job applicant" } });
    fireEvent.change(screen.getByLabelText("Learning goals"), {
      target: { value: "stay concise\nask clarifying questions" },
    });

    fireEvent.click(screen.getByRole("button", { name: "Start practice" }));

    await waitFor(() => expect(mockCreateSession).toHaveBeenCalledTimes(1));
    expect(mockCreateSession).toHaveBeenCalledWith("scenario-1", {
      level: "B2",
      duration_sec: 600,
      correction_mode: "after_turn",
      coach_voice: "default_female",
      ai_role: "HR interviewer",
      user_role: "job applicant",
      learning_goals: ["stay concise", "ask clarifying questions"],
    });
    await waitFor(() => expect(push).toHaveBeenCalledWith("/practice/session-9"));
  });

  it("renders option labels in the closed select triggers instead of raw values", async () => {
    mockScenarios.mockResolvedValueOnce([scenario]);

    renderSetup();

    const role = (await screen.findByLabelText("Your role")) as HTMLInputElement;
    await waitFor(() => expect(role.value).toBe("candidate"));

    const scenarioTrigger = screen.getByLabelText("Scenario");
    const durationTrigger = screen.getByLabelText("Duration");
    const correctionTrigger = screen.getByLabelText("Correction mode");
    const voiceTrigger = screen.getByLabelText("Coach voice");

    // Triggers must show the human-readable labels, never the machine values.
    await waitFor(() => expect(scenarioTrigger.textContent).toContain("Behavioral Interview"));
    expect(scenarioTrigger.textContent).not.toContain("scenario-1");

    expect(durationTrigger.textContent).toContain("10 min");
    expect(durationTrigger.textContent).not.toContain("600");

    expect(correctionTrigger.textContent).toContain("after turn");
    expect(correctionTrigger.textContent).not.toContain("after_turn");

    expect(voiceTrigger.textContent).toContain("Default female");
    expect(voiceTrigger.textContent).not.toContain("default_female");
  });

  it("seeds the deep-linked scenario instead of the first one", async () => {
    const second: Scenario = {
      id: "scenario-2",
      category_id: null,
      slug: "salary-negotiation",
      title: "Salary Negotiation",
      description: "Negotiate an offer.",
      level: "C1",
      ai_role: "hiring manager",
      user_role: "negotiator",
      goals: ["anchor the range"],
      opening_message: "Let's talk numbers.",
      is_active: true,
    };
    mockScenarios.mockResolvedValueOnce([scenario, second]);
    searchParams = new URLSearchParams({ scenario: "scenario-2" });

    renderSetup();

    const role = (await screen.findByLabelText("Your role")) as HTMLInputElement;
    await waitFor(() => expect(role.value).toBe("negotiator"));
    expect(role.value).not.toBe("candidate");
  });

  it("shows a validation error and skips session creation when the role is empty", async () => {
    mockScenarios.mockResolvedValueOnce([scenario]);

    renderSetup();

    const role = (await screen.findByLabelText("Your role")) as HTMLInputElement;
    await waitFor(() => expect(role.value).toBe("candidate"));

    fireEvent.change(role, { target: { value: "  " } });
    fireEvent.click(screen.getByRole("button", { name: "Start practice" }));

    expect(await screen.findByText("Enter the role you will play.")).toBeTruthy();
    expect(mockCreateSession).not.toHaveBeenCalled();
    expect(push).not.toHaveBeenCalled();
  });

  it("falls back to the demo room when the scenario API is unavailable", async () => {
    mockScenarios.mockRejectedValueOnce(new Error("network down"));

    renderSetup();

    const role = (await screen.findByLabelText("Your role")) as HTMLInputElement;
    await waitFor(() => expect(role.value).toBe("candidate"));

    fireEvent.click(screen.getByRole("button", { name: "Start practice" }));

    await waitFor(() => expect(push).toHaveBeenCalledWith("/practice/demo-session"));
    expect(mockCreateSession).not.toHaveBeenCalled();
  });
});
