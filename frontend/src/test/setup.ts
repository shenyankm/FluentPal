// Shared jsdom polyfills for browser boundaries that components touch at render
// time (framer-motion viewport hooks, scroll areas) but that jsdom does not
// implement. Keeping these here lets integration tests render animated UI
// (MetricCard, NumberTicker, BorderBeam, AnimatedGridPattern) deterministically
// without real browser hardware.

import { vi } from "vitest";

class MockIntersectionObserver implements IntersectionObserver {
  readonly root: Element | Document | null = null;
  readonly rootMargin: string = "0px";
  readonly thresholds: ReadonlyArray<number> = [];

  observe(): void {}
  unobserve(): void {}
  disconnect(): void {}
  takeRecords(): IntersectionObserverEntry[] {
    return [];
  }
}

class MockResizeObserver implements ResizeObserver {
  observe(): void {}
  unobserve(): void {}
  disconnect(): void {}
}

if (typeof globalThis.IntersectionObserver === "undefined") {
  globalThis.IntersectionObserver =
    MockIntersectionObserver as unknown as typeof IntersectionObserver;
}

if (typeof globalThis.ResizeObserver === "undefined") {
  globalThis.ResizeObserver = MockResizeObserver as unknown as typeof ResizeObserver;
}

if (typeof Element !== "undefined" && typeof Element.prototype.getAnimations !== "function") {
  // Base UI's ScrollArea reads viewport.getAnimations() to coordinate scroll
  // transitions; jsdom does not implement the Web Animations API, so returning
  // an empty list keeps the component render path from throwing.
  Element.prototype.getAnimations = function getAnimations(): Animation[] {
    return [];
  };
}

if (typeof window !== "undefined" && typeof window.matchMedia !== "function") {
  window.matchMedia = vi.fn().mockImplementation((query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  }));
}
