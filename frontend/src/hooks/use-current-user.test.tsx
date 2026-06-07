// @vitest-environment jsdom

import { cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { useCurrentUser } from "@/hooks/use-current-user";
import { currentUser } from "@/lib/api";
import type { User } from "@/types/api";

vi.mock("@/lib/api", () => ({
  currentUser: vi.fn(),
}));

const mockCurrentUser = vi.mocked(currentUser);

const user: User = {
  id: "user-1",
  email: "learner@example.com",
  display_name: "Learner One",
  role: "user",
  status: "active",
};

afterEach(() => {
  cleanup();
  vi.resetAllMocks();
});

describe("useCurrentUser", () => {
  it("starts loading and stores the authenticated user", async () => {
    mockCurrentUser.mockResolvedValueOnce(user);

    const { result } = renderHook(() => useCurrentUser());

    expect(result.current).toEqual({ user: null, loading: true, error: null });

    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current).toEqual({ user, loading: false, error: null });
    expect(mockCurrentUser).toHaveBeenCalledTimes(1);
  });

  it("stores Error messages for failed account loads", async () => {
    mockCurrentUser.mockRejectedValueOnce(new Error("missing_token"));

    const { result } = renderHook(() => useCurrentUser());

    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current).toEqual({
      user: null,
      loading: false,
      error: "missing_token",
    });
  });

  it("uses a generic message for non-Error failures", async () => {
    mockCurrentUser.mockRejectedValueOnce("offline");

    const { result } = renderHook(() => useCurrentUser());

    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current).toEqual({
      user: null,
      loading: false,
      error: "auth_failed",
    });
  });

  it("does not update state after unmounting", async () => {
    let resolveUser: (value: User) => void = () => {};
    mockCurrentUser.mockImplementationOnce(
      () =>
        new Promise<User>((resolve) => {
          resolveUser = resolve;
        }),
    );

    const { result, unmount } = renderHook(() => useCurrentUser());
    expect(result.current.loading).toBe(true);

    unmount();
    resolveUser(user);

    await Promise.resolve();
    expect(mockCurrentUser).toHaveBeenCalledTimes(1);
  });
});
