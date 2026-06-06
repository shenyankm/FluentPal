// @vitest-environment jsdom

import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { AppShell } from "@/components/app-shell";
import { useCurrentUser } from "@/hooks/use-current-user";
import { I18nProvider } from "@/i18n/provider";

vi.mock("next/navigation", () => ({
  usePathname: () => "/dashboard",
}));

vi.mock("@/hooks/use-mobile", () => ({
  useIsMobile: () => false,
}));

vi.mock("@/components/ui/particles", () => ({
  Particles: () => null,
}));

vi.mock("@/hooks/use-current-user", () => ({
  useCurrentUser: vi.fn(),
}));

const mockUseCurrentUser = vi.mocked(useCurrentUser);

function renderShell() {
  return render(
    <I18nProvider>
      <AppShell>
        <p>Page content</p>
      </AppShell>
    </I18nProvider>,
  );
}

describe("AppShell identity", () => {
  beforeEach(() => {
    mockUseCurrentUser.mockReset();
  });

  afterEach(() => {
    cleanup();
    window.localStorage.clear();
  });

  it("renders the signed-in user's name, email, and initials", () => {
    mockUseCurrentUser.mockReturnValue({
      loading: false,
      error: null,
      user: {
        id: "user-1",
        email: "jordan.kim@example.com",
        display_name: "Jordan Kim",
        role: "user",
        status: "active",
      },
    });

    renderShell();

    expect(screen.getByText("Jordan Kim")).toBeTruthy();
    expect(screen.getByText("jordan.kim@example.com")).toBeTruthy();
    expect(screen.getByText("JK")).toBeTruthy();
    // Hardcoded prototype identity must be gone.
    expect(screen.queryByText("Alex Lee")).toBeNull();
    expect(screen.queryByText("alex.lee@fluentpal.ai")).toBeNull();
  });

  it("falls back to a guest identity when no user is signed in", () => {
    mockUseCurrentUser.mockReturnValue({ loading: false, error: null, user: null });

    renderShell();

    expect(screen.getByText("Guest")).toBeTruthy();
    expect(screen.getByText("Sign in to sync your progress")).toBeTruthy();
  });

  it("shows a loading state while the account is being fetched", () => {
    mockUseCurrentUser.mockReturnValue({ loading: true, error: null, user: null });

    renderShell();

    expect(screen.getByText("Loading account...")).toBeTruthy();
  });
});
