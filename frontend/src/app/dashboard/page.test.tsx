// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import DashboardPage from "@/app/dashboard/page";
import { I18nProvider } from "@/i18n/provider";

// framer-motion (used by NumberTicker/BorderBeam) relies on IntersectionObserver,
// which jsdom does not implement. Provide a minimal no-op stub.
class IntersectionObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
  takeRecords() {
    return [];
  }
}
vi.stubGlobal("IntersectionObserver", IntersectionObserverStub);
import * as api from "@/lib/api";
import type {
  DailyTaskItem,
  LearningPathResponse,
  MistakeItem,
  PracticeSession,
  Recommendations,
  VocabularyItem,
} from "@/types/api";

vi.mock("@/components/app-shell", () => ({
  AppShell: ({ children }: { children: ReactNode }) => <div>{children}</div>,
  PageHeader: () => <header />,
}));

vi.mock("@/lib/api", () => ({
  history: vi.fn(),
  learningPath: vi.fn(),
  dailyTasks: vi.fn(),
  mistakes: vi.fn(),
  recommendations: vi.fn(),
  refreshRecommendations: vi.fn(),
  vocabulary: vi.fn(),
}));

const mockHistory = vi.mocked(api.history);
const mockLearningPath = vi.mocked(api.learningPath);
const mockDailyTasks = vi.mocked(api.dailyTasks);
const mockMistakes = vi.mocked(api.mistakes);
const mockRecommendations = vi.mocked(api.recommendations);
const mockRefreshRecommendations = vi.mocked(api.refreshRecommendations);
const mockVocabulary = vi.mocked(api.vocabulary);

function renderDashboard() {
  return render(
    <I18nProvider>
      <DashboardPage />
    </I18nProvider>,
  );
}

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

const samplePath: LearningPathResponse = {
  learning_paths: [
    {
      id: "path-1",
      title: "Interview Confidence Path",
      current_step: 2,
      plan: [
        { title: "Self introduction", progress: 90 },
        { title: "Project example", progress: 60 },
      ],
    },
  ],
  review_tasks: [
    { id: "review-1", title: "Review STAR answer", status: "pending", task_type: "review" },
  ],
  daily_tasks: [],
};

const sampleTasks: DailyTaskItem[] = [
  { id: "task-1", title: "Speak 20 minutes", status: "pending", points: 10 },
  { id: "task-2", title: "Review phrases", status: "done", points: 10 },
];

const sampleMistakes: MistakeItem[] = [
  {
    id: "mistake-1",
    category: "grammar",
    original: "I are happy",
    corrected: "I am happy",
    note: "",
    status: "new",
  },
];

const sampleVocabulary: VocabularyItem[] = [
  {
    id: "vocab-1",
    phrase: "concrete example",
    translation: "具体例子",
    example_sentence: "Give a concrete example.",
    mastery: 1,
  },
];

const emptyRecommendations: Recommendations = {
  source: "onboarding",
  signals: {},
  items: [],
  generated_at: null,
};

describe("DashboardPage", () => {
  beforeEach(() => {
    mockHistory.mockReset();
    mockLearningPath.mockReset();
    mockDailyTasks.mockReset();
    mockMistakes.mockReset();
    mockRecommendations.mockReset();
    mockRefreshRecommendations.mockReset();
    mockVocabulary.mockReset();
    mockRecommendations.mockResolvedValue(emptyRecommendations);
    mockRefreshRecommendations.mockResolvedValue(emptyRecommendations);
  });

  afterEach(() => {
    cleanup();
    window.localStorage.clear();
  });

  it("renders live metrics, learning path, and review queue for a populated user", async () => {
    mockHistory.mockResolvedValue([sampleSession]);
    mockLearningPath.mockResolvedValue(samplePath);
    mockDailyTasks.mockResolvedValue(sampleTasks);
    mockMistakes.mockResolvedValue(sampleMistakes);
    mockVocabulary.mockResolvedValue(sampleVocabulary);

    renderDashboard();

    // Session count metric reflects history length.
    await waitFor(() => expect(screen.getByText("Sessions")).toBeTruthy());

    // Live learning path title comes from the backend response.
    await waitFor(() => expect(screen.getByText("Interview Confidence Path")).toBeTruthy());
    expect(screen.getByText("Self introduction")).toBeTruthy();
    expect(screen.getByText("Project example")).toBeTruthy();

    // The new-user onboarding card must not be shown when data exists.
    expect(screen.queryByText("Welcome to FluentPal")).toBeNull();

    // Review queue aggregates review tasks, mistakes, and vocabulary.
    fireEvent.click(screen.getByRole("tab", { name: "Review queue" }));
    await waitFor(() => expect(screen.getByText("Review STAR answer")).toBeTruthy());
    expect(screen.getByText("I am happy")).toBeTruthy();
    expect(screen.getByText("concrete example")).toBeTruthy();
  });

  it("shows onboarding and empty states for a brand-new user", async () => {
    mockHistory.mockResolvedValue([]);
    mockLearningPath.mockResolvedValue({ learning_paths: [], review_tasks: [], daily_tasks: [] });
    mockDailyTasks.mockResolvedValue([]);
    mockMistakes.mockResolvedValue([]);
    mockVocabulary.mockResolvedValue([]);

    renderDashboard();

    await waitFor(() => expect(screen.getByText("Welcome to FluentPal")).toBeTruthy());
    expect(screen.getByText("Start your first session")).toBeTruthy();
    expect(
      screen.getByText("No learning path yet. Complete a session to generate one."),
    ).toBeTruthy();
  });

  it("keeps rendering other sections when one data source fails", async () => {
    mockHistory.mockResolvedValue([sampleSession]);
    mockLearningPath.mockRejectedValue(new Error("learning_path_failed"));
    mockDailyTasks.mockResolvedValue(sampleTasks);
    mockMistakes.mockResolvedValue(sampleMistakes);
    mockVocabulary.mockResolvedValue(sampleVocabulary);

    renderDashboard();

    // History-backed metric still renders.
    await waitFor(() => expect(screen.getByText("Sessions")).toBeTruthy());

    // Review queue (mistakes + vocabulary) still renders despite learning-path failure.
    fireEvent.click(screen.getByRole("tab", { name: "Review queue" }));
    await waitFor(() => expect(screen.getByText("I am happy")).toBeTruthy());
    expect(screen.getByText("concrete example")).toBeTruthy();
  });

  it("does not show onboarding when a non-history source fails for a data-less user", async () => {
    // Regression: an outage must not be mistaken for a brand-new user. Every
    // source resolves empty except a non-history source (learning path), which
    // fails. The onboarding card must stay hidden and the failed section keeps
    // showing its own error state.
    mockHistory.mockResolvedValue([]);
    mockLearningPath.mockRejectedValue(new Error("learning_path_failed"));
    mockDailyTasks.mockResolvedValue([]);
    mockMistakes.mockResolvedValue([]);
    mockVocabulary.mockResolvedValue([]);

    renderDashboard();

    // The failed learning-path section surfaces its own error state.
    await waitFor(() =>
      expect(
        screen.getByText("Could not load this section. Other data is unaffected."),
      ).toBeTruthy(),
    );

    // The onboarding card must NOT be shown because a source errored.
    expect(screen.queryByText("Welcome to FluentPal")).toBeNull();
  });
});
