// @vitest-environment jsdom

import { cleanup, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import MistakesPage from "@/app/mistakes/page";
import { I18nProvider } from "@/i18n/provider";
import { apiFetch } from "@/lib/api";

vi.mock("@/components/app-shell", () => ({
  AppShell: ({ children }: { children: ReactNode }) => <div>{children}</div>,
  PageHeader: () => <header />,
}));

vi.mock("@/lib/api", () => ({
  apiFetch: vi.fn(),
}));

const mockApiFetch = vi.mocked(apiFetch);

function renderMistakes() {
  return render(
    <I18nProvider>
      <MistakesPage />
    </I18nProvider>,
  );
}

describe("MistakesPage", () => {
  beforeEach(() => {
    mockApiFetch.mockReset();
  });

  afterEach(() => {
    cleanup();
    window.localStorage.clear();
  });

  it("renders saved mistakes returned by the learner API", async () => {
    mockApiFetch.mockResolvedValue([
      {
        id: "mistake-1",
        category: "grammar",
        original: "I are responsible for the project.",
        corrected: "I am responsible for the project.",
        note: "Use the verb form that matches the subject.",
      },
    ]);

    renderMistakes();

    await waitFor(() => expect(screen.getByText("grammar")).toBeTruthy());
    expect(screen.getByText("I are responsible for the project.")).toBeTruthy();
    expect(screen.getByText("I am responsible for the project.")).toBeTruthy();
    expect(mockApiFetch).toHaveBeenCalledWith("/api/v1/mistakes");
  });

  it("shows the empty state when there are no saved mistakes", async () => {
    mockApiFetch.mockResolvedValue([]);

    renderMistakes();

    await waitFor(() => expect(screen.getByText("No mistakes saved yet.")).toBeTruthy());
  });

  it("shows a load error without rendering the empty state", async () => {
    mockApiFetch.mockRejectedValue(new Error("mistakes_failed"));

    renderMistakes();

    await waitFor(() =>
      expect(screen.getByText("Could not load saved mistakes. Please try again.")).toBeTruthy(),
    );
    expect(screen.queryByText("No mistakes saved yet.")).toBeNull();
  });
});
