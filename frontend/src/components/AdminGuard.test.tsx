// @vitest-environment jsdom

import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { AdminGuard } from "@/components/AdminGuard";
import { useCurrentUser } from "@/hooks/use-current-user";

const replaceMock = vi.hoisted(() => vi.fn());

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    replace: replaceMock,
  }),
}));

vi.mock("@/hooks/use-current-user", () => ({
  useCurrentUser: vi.fn(),
}));

const mockUseCurrentUser = vi.mocked(useCurrentUser);

describe("AdminGuard", () => {
  afterEach(() => {
    cleanup();
  });

  beforeEach(() => {
    replaceMock.mockReset();
    mockUseCurrentUser.mockReset();
  });

  it("renders admin content for administrator accounts", () => {
    mockUseCurrentUser.mockReturnValue({
      loading: false,
      error: null,
      user: {
        id: "admin-1",
        email: "admin@example.com",
        display_name: "Admin",
        role: "admin",
        status: "active",
      },
    });

    render(
      <AdminGuard>
        <p>Admin content</p>
      </AdminGuard>,
    );

    expect(screen.getByText("Admin content")).toBeTruthy();
    expect(replaceMock).not.toHaveBeenCalled();
  });

  it("redirects missing or invalid sessions to login before rendering admin content", async () => {
    mockUseCurrentUser.mockReturnValue({ loading: false, error: null, user: null });

    render(
      <AdminGuard>
        <p>Admin content</p>
      </AdminGuard>,
    );

    expect(screen.queryByText("Admin content")).toBeNull();
    expect(screen.getByText("Checking admin access")).toBeTruthy();
    await waitFor(() => expect(replaceMock).toHaveBeenCalledWith("/auth/login"));
  });

  it("blocks learner accounts without rendering admin content", () => {
    mockUseCurrentUser.mockReturnValue({
      loading: false,
      error: null,
      user: {
        id: "user-1",
        email: "demo@example.com",
        display_name: "Demo",
        role: "user",
        status: "active",
      },
    });

    render(
      <AdminGuard>
        <p>Admin content</p>
      </AdminGuard>,
    );

    expect(screen.queryByText("Admin content")).toBeNull();
    expect(screen.getByText("Admin access required")).toBeTruthy();
    expect(replaceMock).not.toHaveBeenCalled();
  });
});
