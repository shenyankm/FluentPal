// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import NewPracticePage from "@/app/practice/new/page";
import { I18nProvider } from "@/i18n/provider";
import { createSession, scenarios } from "@/lib/api";
import type { Scenario } from "@/types/api";

const pushMock = vi.hoisted(() => vi.fn());
let searchParams = new URLSearchParams();

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: pushMock,
  }),
  useSearchParams: () => searchParams,
}));

vi.mock("@/components/app-shell", () => ({
  AppShell: ({ children }: { children: ReactNode }) => <div>{children}</div>,
  PageHeader: () => <header />,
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

const interviewScenario: Scenario = {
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

const negotiationScenario: Scenario = {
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

function renderNewPracticePage() {
  return render(
    <I18nProvider>
      <NewPracticePage />
    </I18nProvider>,
  );
}

function payloadPreview(): Record<string, unknown> {
  const text = screen.getByTestId("setup-payload").textContent;
  expect(text).toBeTruthy();
  return JSON.parse(text ?? "{}") as Record<string, unknown>;
}

describe("NewPracticePage", () => {
  beforeEach(() => {
    pushMock.mockReset();
    mockScenarios.mockReset();
    mockCreateSession.mockReset();
    searchParams = new URLSearchParams();
  });

  afterEach(() => {
    cleanup();
    document.documentElement.lang = "en-US";
  });

  it("loads the requested scenario and creates a session with the edited payload", async () => {
    mockScenarios.mockResolvedValueOnce([interviewScenario, negotiationScenario]);
    mockCreateSession.mockResolvedValueOnce({
      session: { id: "session-9" } as never,
      ws_url: "/ws/practice/session-9",
      client_session_token: "token",
    });
    searchParams = new URLSearchParams({ scenario: "salary-negotiation" });

    renderNewPracticePage();

    const role = (await screen.findByLabelText("Your role")) as HTMLInputElement;
    await waitFor(() => expect(role.value).toBe("negotiator"));

    expect(screen.getByLabelText("Scenario").textContent).toContain("Salary Negotiation");
    expect(payloadPreview()).toMatchObject({
      scenario_id: "scenario-2",
      level: "C1",
      duration_sec: 600,
      correction_mode: "after_turn",
      coach_voice: "default_female",
      ai_role: "hiring manager",
      user_role: "negotiator",
      learning_goals: ["anchor the range"],
    });

    fireEvent.change(role, { target: { value: "offer candidate" } });
    fireEvent.change(screen.getByLabelText("Learning goals"), {
      target: { value: "state my range\nprotect the relationship" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Start practice" }));

    await waitFor(() => expect(mockCreateSession).toHaveBeenCalledTimes(1));
    expect(mockCreateSession).toHaveBeenCalledWith("scenario-2", {
      level: "C1",
      duration_sec: 600,
      correction_mode: "after_turn",
      coach_voice: "default_female",
      ai_role: "hiring manager",
      user_role: "offer candidate",
      learning_goals: ["state my range", "protect the relationship"],
    });
    expect(pushMock).toHaveBeenCalledWith("/practice/session-9");
  });

  it("shows a validation error and skips the API call when learning goals are empty", async () => {
    mockScenarios.mockResolvedValueOnce([interviewScenario]);

    renderNewPracticePage();

    await waitFor(() =>
      expect((screen.getByLabelText("Your role") as HTMLInputElement).value).toBe("candidate"),
    );

    fireEvent.change(screen.getByLabelText("Learning goals"), { target: { value: "   " } });
    fireEvent.click(screen.getByRole("button", { name: "Start practice" }));

    expect(await screen.findByText("Add at least one learning goal.")).toBeTruthy();
    expect(mockCreateSession).not.toHaveBeenCalled();
    expect(pushMock).not.toHaveBeenCalled();
  });

  it("shows the session creation error without navigating", async () => {
    mockScenarios.mockResolvedValueOnce([interviewScenario]);
    mockCreateSession.mockRejectedValueOnce(new Error("Practice service unavailable"));

    renderNewPracticePage();

    await waitFor(() =>
      expect((screen.getByLabelText("Your role") as HTMLInputElement).value).toBe("candidate"),
    );

    fireEvent.click(screen.getByRole("button", { name: "Start practice" }));

    expect(await screen.findByText("Practice service unavailable")).toBeTruthy();
    expect(pushMock).not.toHaveBeenCalled();
  });
});
