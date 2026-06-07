// @vitest-environment jsdom

import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ReportView } from "@/components/ReportView";
import { I18nProvider } from "@/i18n/provider";
import { sessionAudioAssets, sessionReport, sessionTurns } from "@/lib/api";
import type { AudioAsset, Report, Turn } from "@/types/api";

let sessionId = "session-7";

vi.mock("next/navigation", () => ({
  useParams: () => ({ sessionId }),
}));

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    sessionReport: vi.fn(),
    sessionTurns: vi.fn(),
    sessionAudioAssets: vi.fn(),
  };
});

const mockReport = vi.mocked(sessionReport);
const mockTurns = vi.mocked(sessionTurns);
const mockAudioAssets = vi.mocked(sessionAudioAssets);

const report: Report = {
  id: "report-7",
  session_id: "session-7",
  overall_score: 84,
  cefr_estimate: "B2",
  dimension_scores: { fluency: 80, grammar: 86 },
  summary_zh: "中文总结",
  summary_en: "You spoke clearly and stayed on task.",
  strengths: ["Clear intent", "Good pacing"],
  weaknesses: ["Hesitation"],
  top_corrections: [],
  recommended_phrases: ["Let me give you a concrete example."],
  next_actions: ["Review corrected sentences"],
};

const turn: Turn = {
  id: "turn-1",
  session_id: "session-7",
  turn_index: 0,
  speaker: "user",
  text: "I want to negotiate a higher salary.",
  latency_ms: null,
  created_at: "2026-06-06T00:00:00Z",
};

const asset: AudioAsset = {
  id: "asset-1",
  user_id: "user-1",
  session_id: "session-7",
  storage_provider: "local",
  object_key: "key",
  signed_url: "/media/audio/asset-1.webm",
  duration_sec: 12.5,
  mime_type: "audio/webm",
  created_at: "2026-06-06T00:00:00Z",
};

function renderReport() {
  return render(
    <I18nProvider>
      <ReportView />
    </I18nProvider>,
  );
}

describe("ReportView", () => {
  afterEach(() => {
    cleanup();
    window.localStorage.clear();
    document.documentElement.lang = "en-US";
  });

  beforeEach(() => {
    mockReport.mockReset();
    mockTurns.mockReset();
    mockAudioAssets.mockReset();
    sessionId = "session-7";
  });

  it("shows the loading state until the report resolves", () => {
    mockReport.mockImplementationOnce(() => new Promise(() => {}));
    mockTurns.mockResolvedValueOnce([]);
    mockAudioAssets.mockResolvedValueOnce([]);

    renderReport();

    expect(screen.getByText("Generating report...")).toBeTruthy();
  });

  it("renders summary, transcript, and recordings on a successful load", async () => {
    mockReport.mockResolvedValueOnce(report);
    mockTurns.mockResolvedValueOnce([turn]);
    mockAudioAssets.mockResolvedValueOnce([asset]);

    renderReport();

    // Summary (English locale uses summary_en).
    expect(await screen.findByText("You spoke clearly and stayed on task.")).toBeTruthy();
    // Transcript turn text.
    expect(screen.getByText(/I want to negotiate a higher salary\./)).toBeTruthy();
    // Recording metadata with formatted duration.
    expect(screen.getByText(/audio\/webm · 12\.5s · local/)).toBeTruthy();
    // Empty states are absent when data is present.
    expect(screen.queryByText("No transcript turns captured yet.")).toBeNull();
    expect(screen.queryByText("No recordings saved for this session yet.")).toBeNull();
  });

  it("renders empty states for transcript and recordings when none exist", async () => {
    mockReport.mockResolvedValueOnce(report);
    mockTurns.mockResolvedValueOnce([]);
    mockAudioAssets.mockResolvedValueOnce([]);

    renderReport();

    expect(await screen.findByText("No transcript turns captured yet.")).toBeTruthy();
    expect(screen.getByText("No recordings saved for this session yet.")).toBeTruthy();
  });

  it("keeps the loading state when the report request fails", async () => {
    mockReport.mockRejectedValueOnce(new Error("report unavailable"));
    mockTurns.mockResolvedValueOnce([]);
    mockAudioAssets.mockResolvedValueOnce([]);

    renderReport();

    // The view stays on the loading card rather than crashing on an API error.
    await waitFor(() => expect(mockReport).toHaveBeenCalledTimes(1));
    expect(screen.getByText("Generating report...")).toBeTruthy();
  });

  it("renders rubric dimensions, goal statuses, and phrase usage when present", async () => {
    const rubricReport: Report = {
      ...report,
      rubric_id: "rubric-1",
      rubric_dimension_scores: [
        {
          name: "grammar",
          weight: 0.5,
          score: 78,
          description: "Accurate grammar",
          evidence: ["I goes -> I go"],
        },
      ],
      goal_completions: [
        { goal: "use STAR structure", status: "completed", evidence: ["I used STAR."] },
        { goal: "discuss budget", status: "missed", evidence: [] },
      ],
      phrase_usage: [
        {
          text: "Let me give you a concrete example.",
          translation: "",
          used: true,
          evidence: "Let me give you a concrete example.",
        },
        { text: "Could you clarify that?", translation: "", used: false, evidence: "" },
      ],
    };
    mockReport.mockResolvedValueOnce(rubricReport);
    mockTurns.mockResolvedValueOnce([]);
    mockAudioAssets.mockResolvedValueOnce([]);

    renderReport();

    // Rubric dimension section with evidence snippet.
    expect(await screen.findByText("Rubric dimension scores")).toBeTruthy();
    expect(screen.getByText(/I goes -> I go/)).toBeTruthy();
    // Goal completion statuses.
    expect(screen.getByText("use STAR structure")).toBeTruthy();
    expect(screen.getByText("Completed")).toBeTruthy();
    expect(screen.getByText("Missed")).toBeTruthy();
    // Target phrase usage.
    expect(screen.getByText("Target phrase usage")).toBeTruthy();
    expect(screen.getByText("Used")).toBeTruthy();
    expect(screen.getByText("Not yet used")).toBeTruthy();
  });

  it("shows the goals empty state and hides rubric/phrase sections without rubric data", async () => {
    mockReport.mockResolvedValueOnce(report);
    mockTurns.mockResolvedValueOnce([]);
    mockAudioAssets.mockResolvedValueOnce([]);

    renderReport();

    // The no-rubric report still renders the goals card with an empty state.
    expect(await screen.findByText("No scenario goals were set for this session.")).toBeTruthy();
    // Rubric and phrase-usage sections are absent when their data is empty.
    expect(screen.queryByText("Rubric dimension scores")).toBeNull();
    expect(screen.queryByText("Target phrase usage")).toBeNull();
  });

  it("renders the built-in demo report without calling the API", async () => {
    sessionId = "demo-session";

    renderReport();

    expect(
      await screen.findByText("You completed the main task and can improve natural phrasing."),
    ).toBeTruthy();
    expect(mockReport).not.toHaveBeenCalled();
    expect(mockTurns).not.toHaveBeenCalled();
    expect(mockAudioAssets).not.toHaveBeenCalled();
  });
});
