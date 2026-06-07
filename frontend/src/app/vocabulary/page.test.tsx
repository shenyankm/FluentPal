// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import VocabularyPage from "@/app/vocabulary/page";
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

function renderVocabulary() {
  return render(
    <I18nProvider>
      <VocabularyPage />
    </I18nProvider>,
  );
}

describe("VocabularyPage", () => {
  beforeEach(() => {
    mockApiFetch.mockReset();
  });

  afterEach(() => {
    cleanup();
    window.localStorage.clear();
  });

  it("renders saved phrases with mastery progress", async () => {
    mockApiFetch.mockResolvedValue([
      {
        id: "vocab-1",
        phrase: "concrete example",
        translation: "具体例子",
        example_sentence: "Let me give you a concrete example.",
        mastery: 2,
      },
    ]);

    renderVocabulary();

    await waitFor(() => expect(screen.getByText("concrete example")).toBeTruthy());
    expect(screen.getByText("具体例子")).toBeTruthy();
    expect(screen.getByText("Mastery 2/5")).toBeTruthy();
    expect(mockApiFetch).toHaveBeenCalledWith("/api/v1/vocabulary");
  });

  it("shows the empty state when no phrases are saved", async () => {
    mockApiFetch.mockResolvedValue([]);

    renderVocabulary();

    await waitFor(() => expect(screen.getByText("No phrases saved yet.")).toBeTruthy());
  });

  it("posts a new phrase and refreshes the list", async () => {
    mockApiFetch
      .mockResolvedValueOnce([])
      .mockResolvedValueOnce({})
      .mockResolvedValueOnce([
        {
          id: "vocab-2",
          phrase: "stakeholder alignment",
          translation: "",
          example_sentence: "We need stakeholder alignment before launch.",
          mastery: 1,
        },
      ]);

    renderVocabulary();

    await waitFor(() => expect(screen.getByText("No phrases saved yet.")).toBeTruthy());
    fireEvent.change(screen.getByLabelText("Phrase"), {
      target: { value: "stakeholder alignment" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Add phrase" }));

    await waitFor(() => expect(screen.getByText("stakeholder alignment")).toBeTruthy());
    expect(mockApiFetch).toHaveBeenNthCalledWith(2, "/api/v1/vocabulary", {
      method: "POST",
      body: JSON.stringify({ phrase: "stakeholder alignment" }),
    });
    expect(mockApiFetch).toHaveBeenNthCalledWith(3, "/api/v1/vocabulary");
  });

  it("shows a load error without rendering the empty state", async () => {
    mockApiFetch.mockRejectedValue(new Error("vocabulary_failed"));

    renderVocabulary();

    await waitFor(() =>
      expect(screen.getByText("Could not load saved phrases. Please try again.")).toBeTruthy(),
    );
    expect(screen.queryByText("No phrases saved yet.")).toBeNull();
  });

  it("shows a save error when adding a phrase fails", async () => {
    mockApiFetch.mockResolvedValueOnce([]).mockRejectedValueOnce(new Error("save_failed"));

    renderVocabulary();

    await waitFor(() => expect(screen.getByText("No phrases saved yet.")).toBeTruthy());
    fireEvent.click(screen.getByRole("button", { name: "Add phrase" }));

    await waitFor(() =>
      expect(screen.getByText("Could not save this phrase. Please try again.")).toBeTruthy(),
    );
  });
});
