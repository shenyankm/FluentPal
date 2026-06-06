// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { AuthForm } from "@/components/AuthForm";
import { login, register } from "@/lib/api";

const pushMock = vi.hoisted(() => vi.fn());

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: pushMock,
  }),
}));

vi.mock("@/lib/api", () => ({
  login: vi.fn(),
  register: vi.fn(),
}));

const mockLogin = vi.mocked(login);
const mockRegister = vi.mocked(register);

describe("AuthForm", () => {
  afterEach(() => {
    cleanup();
  });

  beforeEach(() => {
    pushMock.mockReset();
    mockLogin.mockReset();
    mockRegister.mockReset();
  });

  it("renders the login action as a native submit button", () => {
    render(<AuthForm mode="login" />);

    expect(screen.getByRole("button", { name: "Sign in" }).getAttribute("type")).toBe("submit");
  });

  it("renders the register action as a native submit button", () => {
    render(<AuthForm mode="register" />);

    expect(screen.getByRole("button", { name: "Create account" }).getAttribute("type")).toBe(
      "submit",
    );
  });

  it("submits login through the visible action button", async () => {
    mockLogin.mockResolvedValueOnce();

    render(<AuthForm mode="login" />);

    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() =>
      expect(mockLogin).toHaveBeenCalledWith("demo@example.com", "DemoPassword123!"),
    );
    expect(pushMock).toHaveBeenCalledWith("/dashboard");
  });

  it("submits registration through the visible action button", async () => {
    mockRegister.mockResolvedValueOnce();

    render(<AuthForm mode="register" />);

    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "new@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "DemoPassword123!" } });
    fireEvent.change(screen.getByLabelText("Display name"), { target: { value: "New Learner" } });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    await waitFor(() =>
      expect(mockRegister).toHaveBeenCalledWith(
        "new@example.com",
        "DemoPassword123!",
        "New Learner",
      ),
    );
    expect(pushMock).toHaveBeenCalledWith("/onboarding");
  });
});
