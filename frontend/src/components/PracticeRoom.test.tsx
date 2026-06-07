// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { PracticeRoom } from "@/components/PracticeRoom";
import { I18nProvider } from "@/i18n/provider";
import { endSession, getToken } from "@/lib/api";

const push = vi.fn();
let sessionId = "demo-session";

vi.mock("next/navigation", () => ({
  useParams: () => ({ sessionId }),
  useRouter: () => ({ push }),
}));

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    getToken: vi.fn(),
    endSession: vi.fn(),
  };
});

const mockGetToken = vi.mocked(getToken);
const mockEndSession = vi.mocked(endSession);

function renderRoom() {
  return render(
    <I18nProvider>
      <PracticeRoom />
    </I18nProvider>,
  );
}

describe("PracticeRoom", () => {
  afterEach(() => {
    cleanup();
    window.localStorage.clear();
    document.documentElement.lang = "en-US";
  });

  beforeEach(() => {
    push.mockReset();
    mockGetToken.mockReset();
    mockEndSession.mockReset();
    sessionId = "demo-session";
  });

  it("starts in the disconnected state with an empty correction list", () => {
    renderRoom();

    // Status surfaces in the connection metric and the header badge.
    expect(screen.getAllByText("Disconnected").length).toBeGreaterThan(0);
    expect(screen.getByText("Connect and start speaking when ready.")).toBeTruthy();
    expect(screen.getByText("No correction cards yet. Send a turn to generate one.")).toBeTruthy();
  });

  it("switches to demo mode when connecting without a live socket", () => {
    mockGetToken.mockReturnValue(null);

    renderRoom();

    fireEvent.click(screen.getByRole("button", { name: /Connect/i }));

    // No WebSocket is opened for the demo session; status reflects demo mode.
    expect(screen.getAllByText("Demo mode").length).toBeGreaterThan(0);
  });

  it("produces a fallback AI turn and a correction card when no socket is connected", async () => {
    renderRoom();

    fireEvent.click(screen.getByRole("button", { name: "Send turn" }));

    // The fallback flow echoes the user draft and adds a coaching AI reply.
    expect(
      await screen.findByText("Good. Now add one specific result so your answer sounds stronger."),
    ).toBeTruthy();
    // A correction card is generated from the draft.
    expect(screen.getByText("expression")).toBeTruthy();
    expect(screen.getByText("I want to improve my English for interviews.")).toBeTruthy();
    expect(screen.getByText("want 后面通常接 to do；working on 更自然。")).toBeTruthy();
    // Empty-state hint is gone once a card exists.
    expect(screen.queryByText("No correction cards yet. Send a turn to generate one.")).toBeNull();
  });

  it("renders the report-ready card after ending a demo session", async () => {
    renderRoom();

    fireEvent.click(screen.getByRole("button", { name: "End" }));

    expect(await screen.findByText("Report ready")).toBeTruthy();
    // Demo report summary and CEFR estimate are shown.
    expect(
      screen.getByText(/You completed the main task and can improve natural phrasing\./),
    ).toBeTruthy();
    expect(mockEndSession).not.toHaveBeenCalled();
  });

  it("ends a live session through the API and navigates to the report", async () => {
    sessionId = "session-42";
    mockEndSession.mockResolvedValueOnce({
      id: "report-42",
      session_id: "session-42",
      status: "ready",
      overall_score: 91,
      cefr_estimate: "B2",
      dimension_scores: { fluency: 90 },
      summary_zh: "总结",
      summary_en: "Great work overall.",
      strengths: [],
      weaknesses: [],
      top_corrections: [],
      recommended_phrases: [],
      next_actions: [],
    });

    renderRoom();

    fireEvent.click(screen.getByRole("button", { name: "End" }));

    await waitFor(() => expect(mockEndSession).toHaveBeenCalledWith("session-42"));
    await waitFor(() => expect(push).toHaveBeenCalledWith("/practice/session-42/report"));
  });
});
