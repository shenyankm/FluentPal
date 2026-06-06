// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import PronunciationPage from "@/app/pronunciation/page";
import { I18nProvider } from "@/i18n/provider";
import { apiFetch } from "@/lib/api";

vi.mock("@/components/app-shell", () => ({
  AppShell: ({ children }: { children: ReactNode }) => <div>{children}</div>,
  PageHeader: () => <header />,
}));

// NumberTicker animates its value via framer-motion's useInView (IntersectionObserver),
// which is unavailable in jsdom. Render the value synchronously for deterministic assertions.
vi.mock("@/components/ui/number-ticker", () => ({
  NumberTicker: ({ value, decimalPlaces = 0 }: { value: number; decimalPlaces?: number }) => (
    <span>{value.toFixed(decimalPlaces)}</span>
  ),
}));

vi.mock("@/lib/api", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api")>("@/lib/api");
  return {
    ...actual,
    apiFetch: vi.fn(),
  };
});

const mockApiFetch = vi.mocked(apiFetch);

function renderPage() {
  return render(
    <I18nProvider>
      <PronunciationPage />
    </I18nProvider>,
  );
}

describe("PronunciationPage", () => {
  afterEach(() => {
    cleanup();
    window.localStorage.clear();
    document.documentElement.lang = "en-US";
  });

  beforeEach(() => {
    mockApiFetch.mockReset();
  });

  it("renders metrics when the assessment succeeds", async () => {
    mockApiFetch.mockResolvedValueOnce({
      score: 88,
      speech_rate_wpm: 120,
      pause_ratio: 0.2,
      filler_count: 3,
    });

    renderPage();

    fireEvent.click(screen.getByRole("button", { name: "Assess pronunciation" }));

    expect(await screen.findByText("88")).toBeTruthy();
    expect(screen.getByText("120")).toBeTruthy();
    // The pause metric renders its numeric value and "%" suffix as separate nodes.
    expect(screen.getByText("20")).toBeTruthy();
    expect(screen.getByText("3")).toBeTruthy();
  });

  it("shows a translated inline error without crashing when the assessment fails", async () => {
    mockApiFetch.mockRejectedValueOnce(new Error("network down"));

    renderPage();

    fireEvent.click(screen.getByRole("button", { name: "Assess pronunciation" }));

    expect(
      await screen.findByText("Could not assess pronunciation. Please try again."),
    ).toBeTruthy();
    expect(screen.getByText("Assessment failed")).toBeTruthy();
  });

  it("maps known detail codes to a specific translated message", async () => {
    mockApiFetch.mockRejectedValueOnce(new Error("audio_asset_not_found"));

    renderPage();

    fireEvent.click(screen.getByRole("button", { name: "Assess pronunciation" }));

    expect(
      await screen.findByText("The recording could not be found. Record again and retry."),
    ).toBeTruthy();
  });

  it("keeps the previous result visible and clears the error on retry", async () => {
    mockApiFetch
      .mockResolvedValueOnce({
        score: 88,
        speech_rate_wpm: 120,
        pause_ratio: 0.2,
        filler_count: 3,
      })
      .mockRejectedValueOnce(new Error("network down"));

    renderPage();

    const button = screen.getByRole("button", { name: "Assess pronunciation" });

    fireEvent.click(button);
    expect(await screen.findByText("88")).toBeTruthy();

    fireEvent.click(button);
    expect(
      await screen.findByText("Could not assess pronunciation. Please try again."),
    ).toBeTruthy();
    // Previous result remains rendered alongside the error.
    expect(screen.getByText("88")).toBeTruthy();

    // A successful retry clears the error.
    mockApiFetch.mockResolvedValueOnce({
      score: 91,
      speech_rate_wpm: 130,
      pause_ratio: 0.1,
      filler_count: 1,
    });
    fireEvent.click(button);

    await waitFor(() =>
      expect(screen.queryByText("Could not assess pronunciation. Please try again.")).toBeNull(),
    );
    expect(screen.getByText("91")).toBeTruthy();
  });
});
