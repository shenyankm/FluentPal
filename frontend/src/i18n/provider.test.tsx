// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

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
});

