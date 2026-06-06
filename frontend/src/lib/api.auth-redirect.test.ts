// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { apiFetch } from "@/lib/api";

const TOKEN_KEY = "fluentpal_token";

function mockResponse(status: number, body: string): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => body,
    json: async () => ({ data: null }),
  } as unknown as Response;
}

function setPathname(pathname: string): void {
  // window.location is not configurable in jsdom, so swap in a stub object.
  Object.defineProperty(window, "location", {
    configurable: true,
    value: { pathname, assign: vi.fn() },
  });
}

describe("apiFetch 401 handling", () => {
  beforeEach(() => {
    window.localStorage.setItem(TOKEN_KEY, "stale-token");
    setPathname("/dashboard");
  });

  afterEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  it("clears the token and redirects to login on a 401 from a data endpoint", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => mockResponse(401, "Unauthorized")),
    );

    await expect(apiFetch("/api/v1/history")).rejects.toThrow("Unauthorized");

    expect(window.localStorage.getItem(TOKEN_KEY)).toBeNull();
    expect(window.location.assign).toHaveBeenCalledWith("/auth/login");
  });

  it("does not redirect for a 401 from the login endpoint", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => mockResponse(401, "Invalid credentials")),
    );

    await expect(apiFetch("/api/v1/auth/login", { method: "POST", body: "{}" })).rejects.toThrow(
      "Invalid credentials",
    );

    // The login form keeps its own token state and inline error, so the
    // interceptor must leave both the token and the location untouched.
    expect(window.localStorage.getItem(TOKEN_KEY)).toBe("stale-token");
    expect(window.location.assign).not.toHaveBeenCalled();
  });

  it("does not redirect for a 401 from the register endpoint", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => mockResponse(401, "Registration failed")),
    );

    await expect(apiFetch("/api/v1/auth/register", { method: "POST", body: "{}" })).rejects.toThrow(
      "Registration failed",
    );

    expect(window.location.assign).not.toHaveBeenCalled();
  });

  it("clears the token but avoids a redirect loop while already on an auth route", async () => {
    setPathname("/auth/login");
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => mockResponse(401, "Unauthorized")),
    );

    await expect(apiFetch("/api/v1/history")).rejects.toThrow("Unauthorized");

    expect(window.localStorage.getItem(TOKEN_KEY)).toBeNull();
    expect(window.location.assign).not.toHaveBeenCalled();
  });

  it("does not redirect on non-401 errors", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => mockResponse(500, "Server error")),
    );

    await expect(apiFetch("/api/v1/history")).rejects.toThrow("Server error");

    expect(window.localStorage.getItem(TOKEN_KEY)).toBe("stale-token");
    expect(window.location.assign).not.toHaveBeenCalled();
  });
});
