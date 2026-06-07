// @vitest-environment jsdom

import { cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { useAsyncResource } from "@/hooks/use-async-resource";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("useAsyncResource", () => {
  it("starts loading and stores resolved data", async () => {
    const loader = vi.fn(async () => ["session-1", "session-2"]);

    const { result } = renderHook(() => useAsyncResource(loader));

    expect(result.current).toEqual({ data: null, loading: true, error: null });

    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current).toEqual({
      data: ["session-1", "session-2"],
      loading: false,
      error: null,
    });
    expect(loader).toHaveBeenCalledTimes(1);
  });

  it("stores Error messages without keeping stale data", async () => {
    const loader = vi.fn(async () => {
      throw new Error("learning_path_failed");
    });

    const { result } = renderHook(() => useAsyncResource(loader));

    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current).toEqual({
      data: null,
      loading: false,
      error: "learning_path_failed",
    });
  });

  it("uses a generic message for non-Error rejections", async () => {
    const loader = vi.fn(async () => {
      throw "offline";
    });

    const { result } = renderHook(() => useAsyncResource(loader));

    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current).toEqual({
      data: null,
      loading: false,
      error: "request_failed",
    });
  });

  it("does not update state after unmounting", async () => {
    let resolveLoader: (value: string) => void = () => {};
    const loader = vi.fn(
      () =>
        new Promise<string>((resolve) => {
          resolveLoader = resolve;
        }),
    );

    const { result, unmount } = renderHook(() => useAsyncResource(loader));
    expect(result.current.loading).toBe(true);

    unmount();
    resolveLoader("late-data");

    await Promise.resolve();
    expect(loader).toHaveBeenCalledTimes(1);
  });
});
