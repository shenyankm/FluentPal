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

  it("starts from the default locale even when zh-CN is persisted, then adopts it after mount", async () => {
    // Reset the module so the locale store starts from its initial state,
    // making the "first render" assertion deterministic regardless of test
    // order. (Mirrors a fresh page load where the module re-initializes.)
    vi.resetModules();
    window.localStorage.setItem(localeStorageKey, "zh-CN");

    const { I18nProvider: FreshProvider, useI18n: useFreshI18n } = await import("@/i18n/provider");

    const renderedLocales: string[] = [];

    function RecordingProbe() {
      const { locale } = useFreshI18n();
      renderedLocales.push(locale);
      return <p>{locale}</p>;
    }

    render(
      <FreshProvider>
        <RecordingProbe />
      </FreshProvider>,
    );

    // The first render must be the default locale (matching SSR) so React
    // hydration — including independently-hydrating Suspense subtrees — never
    // sees a server/client mismatch.
    expect(renderedLocales[0]).toBe("en-US");

    // Once mounted, the persisted preference is adopted.
    await waitFor(() => expect(screen.getByText("zh-CN")).toBeTruthy());
    expect(renderedLocales.at(-1)).toBe("zh-CN");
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
