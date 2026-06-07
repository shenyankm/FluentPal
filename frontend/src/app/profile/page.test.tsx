// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import ProfilePage from "@/app/profile/page";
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

function renderProfile() {
  return render(
    <I18nProvider>
      <ProfilePage />
    </I18nProvider>,
  );
}

describe("ProfilePage", () => {
  beforeEach(() => {
    mockApiFetch.mockReset();
  });

  afterEach(() => {
    cleanup();
    window.localStorage.clear();
  });

  it("saves the learner profile payload and shows success feedback", async () => {
    mockApiFetch.mockResolvedValue({});

    renderProfile();

    fireEvent.change(screen.getByLabelText("Industry"), {
      target: { value: "Healthcare" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save profile" }));

    await waitFor(() => expect(screen.getByText("Profile saved")).toBeTruthy());
    expect(mockApiFetch).toHaveBeenCalledWith("/api/v1/me/profile", {
      method: "PATCH",
      body: JSON.stringify({
        native_language: "zh-CN",
        target_level: "B1",
        goals: ["Interview", "Meeting"],
        industry: "Healthcare",
        accent_preference: "neutral",
        daily_minutes_goal: 20,
      }),
    });
  });

  it("shows a save error when the profile API rejects", async () => {
    mockApiFetch.mockRejectedValue(new Error("profile_failed"));

    renderProfile();

    fireEvent.click(screen.getByRole("button", { name: "Save profile" }));

    await waitFor(() =>
      expect(screen.getByText("Could not save profile. Please try again.")).toBeTruthy(),
    );
    expect(screen.queryByText("Profile saved")).toBeNull();
  });
});
