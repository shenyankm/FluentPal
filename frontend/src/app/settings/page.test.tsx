// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import SettingsPage from "@/app/settings/page";
import { localeStorageKey } from "@/i18n/config";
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

describe("SettingsPage i18n", () => {
  afterEach(() => {
    cleanup();
    window.localStorage.clear();
    document.documentElement.lang = "en-US";
  });

  beforeEach(() => {
    mockApiFetch.mockReset();
  });

  it("switches language through the rendered selector and saves the selected UI language", async () => {
    mockApiFetch.mockResolvedValueOnce({});

    render(
      <I18nProvider>
        <SettingsPage />
      </I18nProvider>,
    );

    expect(screen.getByText("Practice settings")).toBeTruthy();
    fireEvent.click(screen.getByRole("combobox", { name: "Select language" }));
    const chineseOption = await screen.findByRole("option", { name: "Simplified Chinese" });
    fireEvent.pointerDown(chineseOption, { pointerType: "mouse" });
    fireEvent.click(chineseOption);

    await waitFor(() => expect(screen.getByText("练习设置")).toBeTruthy());
    expect(document.documentElement.lang).toBe("zh-CN");
    expect(window.localStorage.getItem(localeStorageKey)).toBe("zh-CN");

    fireEvent.click(screen.getByRole("button", { name: "保存设置" }));

    await waitFor(() => expect(mockApiFetch).toHaveBeenCalledTimes(1));
    expect(mockApiFetch).toHaveBeenCalledWith("/api/v1/me/settings", {
      method: "PATCH",
      body: JSON.stringify({
        save_audio: true,
        correction_mode: "after_turn",
        preferred_voice: "default_female",
        ui_language: "zh-CN",
      }),
    });
  });
});
