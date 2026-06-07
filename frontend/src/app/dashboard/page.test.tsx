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
  Recommendation,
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
  vocabulary: vi.fn(),
  recommendations: vi.fn(),
}));

const mockHistory = vi.mocked(api.history);
const mockLearningPath = vi.mocked(api.learningPath);
const mockDailyTasks = vi.mocked(api.dailyTasks);
const mockMistakes = vi.mocked(api.mistakes);
const mockVocabulary = vi.mocked(api.vocabulary);
const mockRecommendations = vi.mocked(api.recommendations);

const sampleRecommendation: Recommendation = {
  source: "evidence",
  headline: "Focus next on your recurring grammar mistakes.",
  evidence_signature: "sig-1",
  scenarios: [
    {
      scenario_id: "scenario-1",
      slug: "behavioral-interview",
      title: "Behavioral Interview",
      level: "B1",
      reason: "Matches your goal: interview.",
    },
  ],
  phrase_drills: [
    { phrase: "Let me give you a concrete example.", reason: "Recommended by your latest report." },
  ],
  review_tasks: [
    {
      kind: "error_category",
      title: "Review your recurring grammar mistakes.",
      reason: "This error type appears repeatedly across your sessions.",
    },
  ],
};

const onboardingRecommendation: Recommendation = {
  source: "onboarding",
  headline: "Begin your first guided speaking session.",
  evidence_signature: "sig-new",
  scenarios: [
    {
      scenario_id: "scenario-1",
      slug: "behavioral-interview",
      title: "Behavioral Interview",
      level: "B1",
      reason: "A fresh scenario to broaden your speaking practice.",
    },
  ],
  phrase_drills: [
    { phrase: "Could you clarify what you mean by that?", reason: "Keeps a conversation flowing." },
  ],
  review_tasks: [
    {
      kind: "onboarding",
      title: "Set a daily speaking goal.",
      reason: "A routine makes progress measurable.",
    },
  ],
};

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

describe("DashboardPage", () => {
  beforeEach(() => {
    mockHistory.mockReset();
    mockLearningPath.mockReset();
    mockDailyTasks.mockReset();
    mockMistakes.mockReset();
    mockVocabulary.mockReset();
    mockRecommendations.mockReset();
    // Recommendations resolve independently; individual tests override as needed.
    mockRecommendations.mockResolvedValue(sampleRecommendation);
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

    // Adaptive recommendations render with their headline and reasons.
    expect(screen.getByText("Focus next on your recurring grammar mistakes.")).toBeTruthy();
    expect(screen.getByText("Review your recurring grammar mistakes.")).toBeTruthy();
    expect(
      screen.getByText("This error type appears repeatedly across your sessions."),
    ).toBeTruthy();
  });

  it("shows the recommendations error state without breaking other sections", async () => {
    mockHistory.mockResolvedValue([sampleSession]);
    mockLearningPath.mockResolvedValue(samplePath);
    mockDailyTasks.mockResolvedValue(sampleTasks);
    mockMistakes.mockResolvedValue(sampleMistakes);
    mockVocabulary.mockResolvedValue(sampleVocabulary);
    mockRecommendations.mockRejectedValue(new Error("recommendations_failed"));

    renderDashboard();

    // The recommendations panel surfaces its own error state.
    await waitFor(() =>
      expect(
        screen.getByText("Could not load recommendations. Other data is unaffected."),
      ).toBeTruthy(),
    );

    // Other sections still render despite the recommendations failure.
    expect(screen.getByText("Interview Confidence Path")).toBeTruthy();
  });

  it("shows onboarding and empty states for a brand-new user", async () => {
    mockHistory.mockResolvedValue([]);
    mockLearningPath.mockResolvedValue({ learning_paths: [], review_tasks: [], daily_tasks: [] });
    mockDailyTasks.mockResolvedValue([]);
    mockMistakes.mockResolvedValue([]);
    mockVocabulary.mockResolvedValue([]);
    mockRecommendations.mockResolvedValue(onboardingRecommendation);

    renderDashboard();

    await waitFor(() => expect(screen.getByText("Welcome to FluentPal")).toBeTruthy());
    expect(screen.getByText("Start your first session")).toBeTruthy();
    expect(
      screen.getByText("No learning path yet. Complete a session to generate one."),
    ).toBeTruthy();

    // A brand-new user still receives useful onboarding recommendations.
    await waitFor(() =>
      expect(screen.getByText("Begin your first guided speaking session.")).toBeTruthy(),
    );
    expect(screen.getByText("Set a daily speaking goal.")).toBeTruthy();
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
