// @vitest-environment jsdom

import { cleanup, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import HistoryPage from "@/app/history/page";
import { I18nProvider } from "@/i18n/provider";
import { history } from "@/lib/api";
import type { PracticeSession } from "@/types/api";

vi.mock("@/components/app-shell", () => ({
  AppShell: ({ children }: { children: ReactNode }) => <div>{children}</div>,
  PageHeader: () => <header />,
}));

vi.mock("@/lib/api", () => ({
  history: vi.fn(),
}));

const mockHistory = vi.mocked(history);

const sampleSession: PracticeSession = {
  id: "session-1",
  user_id: "user-1",
  scenario_id: "scenario-1",
  status: "completed",
  level: "B1",
  duration_sec: 600,
  correction_mode: "after_turn",
  coach_voice: "default_female",
  ai_role: "HR interviewer",
  user_role: "candidate",
  learning_goals: ["use STAR structure"],
  created_at: "2026-06-01T10:00:00Z",
  started_at: "2026-06-01T10:00:00Z",
  ended_at: "2026-06-01T10:10:00Z",
};

function renderHistory() {
  return render(
    <I18nProvider>
      <HistoryPage />
    </I18nProvider>,
  );
}

describe("HistoryPage", () => {
  beforeEach(() => {
    mockHistory.mockReset();
  });

  afterEach(() => {
    cleanup();
    window.localStorage.clear();
  });

  it("renders practice sessions with report links", async () => {
    mockHistory.mockResolvedValue([sampleSession]);

    renderHistory();

    await waitFor(() => expect(screen.getByText("HR interviewer")).toBeTruthy());
    expect(screen.getByText("completed")).toBeTruthy();
    expect(screen.queryByText("No history yet. Complete a practice session first.")).toBeNull();
    expect(screen.getByRole("button", { name: "Open" }).getAttribute("href")).toBe(
      "/practice/session-1/report",
    );
  });

  it("shows the empty state when the learner has no sessions", async () => {
    mockHistory.mockResolvedValue([]);

    renderHistory();

    await waitFor(() =>
      expect(screen.getByText("No history yet. Complete a practice session first.")).toBeTruthy(),
    );
  });

  it("surfaces history API failures without pretending the list is empty", async () => {
    mockHistory.mockRejectedValue(new Error("history_failed"));

    renderHistory();

    await waitFor(() =>
      expect(screen.getByText("Could not load practice history. Please try again.")).toBeTruthy(),
    );
    expect(screen.queryByText("No history yet. Complete a practice session first.")).toBeNull();
  });
});
