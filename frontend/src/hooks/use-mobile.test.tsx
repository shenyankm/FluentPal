// @vitest-environment jsdom

import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { useIsMobile } from "@/hooks/use-mobile";

type ChangeListener = () => void;

function setViewportWidth(width: number) {
  Object.defineProperty(window, "innerWidth", {
    configurable: true,
    writable: true,
    value: width,
  });
}

function installMatchMediaMock() {
  let changeListener: ChangeListener | null = null;
  const mediaQuery = {
    matches: false,
    media: "(max-width: 767px)",
    onchange: null,
    addEventListener: vi.fn((event: string, listener: ChangeListener) => {
      if (event === "change") {
        changeListener = listener;
      }
    }),
    removeEventListener: vi.fn((event: string, listener: ChangeListener) => {
      if (event === "change" && changeListener === listener) {
        changeListener = null;
      }
    }),
    addListener: vi.fn(),
    removeListener: vi.fn(),
    dispatchEvent: vi.fn(),
  } as unknown as MediaQueryList;

  const matchMedia = vi.fn(() => mediaQuery);
  Object.defineProperty(window, "matchMedia", {
    configurable: true,
    writable: true,
    value: matchMedia,
  });

  return {
    matchMedia,
    mediaQuery,
    emitChange() {
      changeListener?.();
    },
  };
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("useIsMobile", () => {
  it("returns true when the viewport is below the mobile breakpoint", async () => {
    setViewportWidth(500);
    const { matchMedia } = installMatchMediaMock();

    const { result } = renderHook(() => useIsMobile());

    await waitFor(() => expect(result.current).toBe(true));
    expect(matchMedia).toHaveBeenCalledWith("(max-width: 767px)");
  });

  it("returns false when the viewport is at or above the mobile breakpoint", async () => {
    setViewportWidth(768);
    installMatchMediaMock();

    const { result } = renderHook(() => useIsMobile());

    await waitFor(() => expect(result.current).toBe(false));
  });

  it("updates on media query changes and removes the listener on unmount", async () => {
    setViewportWidth(900);
    const media = installMatchMediaMock();

    const { result, unmount } = renderHook(() => useIsMobile());
    await waitFor(() => expect(result.current).toBe(false));

    setViewportWidth(640);
    act(() => media.emitChange());
    await waitFor(() => expect(result.current).toBe(true));

    unmount();
    expect(media.mediaQuery.removeEventListener).toHaveBeenCalledWith(
      "change",
      expect.any(Function),
    );
  });
});
