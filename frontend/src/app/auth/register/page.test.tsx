// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import RegisterPage from "@/app/auth/register/page";
import { I18nProvider } from "@/i18n/provider";
import { register } from "@/lib/api";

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
  register: vi.fn(),
}));

const mockRegister = vi.mocked(register);

function renderRegisterPage() {
  return render(
    <I18nProvider>
      <RegisterPage />
    </I18nProvider>,
  );
}

describe("RegisterPage", () => {
  beforeEach(() => {
    pushMock.mockReset();
    mockRegister.mockReset();
  });

  afterEach(() => {
    cleanup();
  });

  it("submits visible account details and routes to onboarding", async () => {
    mockRegister.mockResolvedValueOnce();

    renderRegisterPage();

    expect(screen.getByText("Create your learner profile")).toBeTruthy();

    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "new@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "DemoPassword123!" },
    });
    fireEvent.change(screen.getByLabelText("Display name"), {
      target: { value: "New Learner" },
    });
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

  it("shows the registration failure message without navigating", async () => {
    mockRegister.mockRejectedValueOnce(new Error("Email is already registered"));

    renderRegisterPage();

    fireEvent.change(screen.getByLabelText("Email"), {
      target: { value: "taken@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "DemoPassword123!" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));

    await waitFor(() => expect(screen.getByText("Authentication failed")).toBeTruthy());
    expect(screen.getAllByText("Email is already registered").length).toBeGreaterThan(0);
    expect(pushMock).not.toHaveBeenCalled();
  });
});
