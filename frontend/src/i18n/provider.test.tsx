// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { localeStorageKey } from "@/i18n/config";
import { I18nProvider, useI18n } from "@/i18n/provider";

function Probe() {
  const { locale, setLocale, t } = useI18n();

  return (
    <div>
      <p>{locale}</p>
      <p>{t("auth.signIn")}</p>
      <button type="button" onClick={() => setLocale("zh-CN")}>
        switch
      </button>
    </div>
  );
}

describe("I18nProvider", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    cleanup();
    window.localStorage.clear();
    document.documentElement.lang = "en-US";
  });

  it("updates translated copy, document lang, and persisted locale", async () => {
    render(
      <I18nProvider>
        <Probe />
      </I18nProvider>,
    );

    expect(screen.getByText("Sign in")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "switch" }));

    await waitFor(() => expect(screen.getByText("登录")).toBeTruthy());
    expect(document.documentElement.lang).toBe("zh-CN");
    expect(window.localStorage.getItem(localeStorageKey)).toBe("zh-CN");
  });

  it("falls back to the default locale when the stored value is invalid", async () => {
    window.localStorage.setItem(localeStorageKey, "fr-FR");

    render(
      <I18nProvider>
        <Probe />
      </I18nProvider>,
    );

    await waitFor(() => expect(screen.getByText("Sign in")).toBeTruthy());
    expect(document.documentElement.lang).toBe("en-US");
    expect(window.localStorage.getItem(localeStorageKey)).toBe("en-US");
  });

  it("keeps the provider working when browser storage is unavailable", async () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("blocked");
    });

    render(
      <I18nProvider>
        <Probe />
      </I18nProvider>,
    );

    expect(screen.getByText("Sign in")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "switch" }));

    await waitFor(() => expect(screen.getByText("登录")).toBeTruthy());
    expect(document.documentElement.lang).toBe("zh-CN");
  });
});
