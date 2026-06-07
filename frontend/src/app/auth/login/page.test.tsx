// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import LoginPage from "@/app/auth/login/page";
import { I18nProvider } from "@/i18n/provider";
import { login } from "@/lib/api";

const pushMock = vi.hoisted(() => vi.fn());

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: pushMock,
  }),
}));

vi.mock("@/components/app-shell", () => ({
  PageHeader: () => <header />,
}));

vi.mock("@/lib/api", () => ({
  login: vi.fn(),
}));

const mockLogin = vi.mocked(login);

function renderLoginPage() {
  return render(
    <I18nProvider>
      <LoginPage />
    </I18nProvider>,
  );
}

describe("LoginPage", () => {
  beforeEach(() => {
    pushMock.mockReset();
    mockLogin.mockReset();
  });

  afterEach(() => {
    cleanup();
  });

  it("submits the demo credentials and routes to the dashboard", async () => {
    mockLogin.mockResolvedValueOnce();

    renderLoginPage();

    expect(screen.getByText("Welcome back")).toBeTruthy();
    expect(screen.getByText("No account?")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Create one" }).getAttribute("href")).toBe(
      "/auth/register",
    );

    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() =>
      expect(mockLogin).toHaveBeenCalledWith("demo@example.com", "DemoPassword123!"),
    );
    expect(pushMock).toHaveBeenCalledWith("/dashboard");
  });

  it("shows the login failure message without navigating", async () => {
    mockLogin.mockRejectedValueOnce(new Error("Invalid email or password"));

    renderLoginPage();

    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => expect(screen.getByText("Authentication failed")).toBeTruthy());
    expect(screen.getAllByText("Invalid email or password").length).toBeGreaterThan(0);
    expect(pushMock).not.toHaveBeenCalled();
  });
});
