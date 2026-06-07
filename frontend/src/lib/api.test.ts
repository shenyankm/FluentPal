import { afterEach, describe, expect, it, vi } from "vitest";

import { apiFetch, buildSessionPayload, defaultSessionConfig, wsUrl } from "@/lib/api";
import type { Scenario } from "@/types/api";

function mockResponse(body: string, ok: boolean): Response {
  return {
    ok,
    status: ok ? 200 : 500,
    text: async () => body,
    json: async () => JSON.parse(body),
  } as unknown as Response;
}

describe("apiFetch error handling", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("extracts the detail field from a JSON error body", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => mockResponse(JSON.stringify({ detail: "audio_asset_not_found" }), false)),
    );

    await expect(apiFetch("/api/v1/pronunciation/assess")).rejects.toThrow("audio_asset_not_found");
  });

  it("falls back to the raw body when it is not JSON", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => mockResponse("Internal Server Error", false)),
    );

    await expect(apiFetch("/api/v1/pronunciation/assess")).rejects.toThrow("Internal Server Error");
  });

  it("falls back to the raw body when the JSON has no string detail", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => mockResponse(JSON.stringify({ detail: { code: 1 } }), false)),
    );

    await expect(apiFetch("/api/v1/pronunciation/assess")).rejects.toThrow(
      JSON.stringify({ detail: { code: 1 } }),
    );
  });

  it("returns the envelope data on success", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => mockResponse(JSON.stringify({ data: { score: 88 } }), true)),
    );

    await expect(apiFetch("/api/v1/pronunciation/assess")).resolves.toEqual({ score: 88 });
  });

  it("sends HttpOnly cookie credentials without bearer headers", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      void input;
      void init;
      return mockResponse(JSON.stringify({ data: { ok: true } }), true);
    });
    vi.stubGlobal("fetch", fetchMock);

    await apiFetch("/api/v1/history");

    const init = fetchMock.mock.calls[0]?.[1];
    expect(init?.credentials).toBe("include");
    const headers = init?.headers as Headers;
    expect(headers.get("Authorization")).toBeNull();
  });
});

describe("wsUrl", () => {
  it("converts the configured HTTP API base to a WebSocket URL", () => {
    expect(wsUrl("/ws/practice/session-1", "token value")).toBe(
      "ws://localhost:8000/ws/practice/session-1?token=token%20value",
    );
  });

  it("omits the token query when none is supplied so cookie auth is used", () => {
    expect(wsUrl("/ws/practice/session-1")).toBe("ws://localhost:8000/ws/practice/session-1");
  });
});

const scenario: Scenario = {
  id: "scenario-1",
  category_id: null,
  slug: "behavioral-interview",
  title: "Behavioral Interview",
  description: "Practice STAR answers.",
  level: "B2",
  ai_role: "HR interviewer",
  user_role: "candidate",
  goals: ["answer behavioral questions", "use STAR structure"],
  opening_message: "Tell me about yourself.",
  is_active: true,
};

describe("defaultSessionConfig", () => {
  it("derives editable defaults from the selected scenario", () => {
    expect(defaultSessionConfig(scenario)).toEqual({
      level: "B2",
      duration_sec: 600,
      correction_mode: "after_turn",
      coach_voice: "default_female",
      ai_role: "HR interviewer",
      user_role: "candidate",
      learning_goals: ["answer behavioral questions", "use STAR structure"],
    });
  });
});

describe("buildSessionPayload", () => {
  it("maps the configured values onto the session creation payload", () => {
    const payload = buildSessionPayload("scenario-1", {
      level: "B1",
      duration_sec: 900,
      correction_mode: "live_light",
      coach_voice: "warm_female",
      ai_role: "HR interviewer",
      user_role: "candidate",
      learning_goals: ["reduce filler words"],
    });

    expect(payload).toEqual({
      scenario_id: "scenario-1",
      level: "B1",
      duration_sec: 900,
      correction_mode: "live_light",
      coach_voice: "warm_female",
      ai_role: "HR interviewer",
      user_role: "candidate",
      learning_goals: ["reduce filler words"],
    });
  });

  it("trims and drops blank learning goals", () => {
    const payload = buildSessionPayload("scenario-1", {
      ...defaultSessionConfig(scenario),
      learning_goals: ["  keep this  ", "   ", ""],
    });

    expect(payload.learning_goals).toEqual(["keep this"]);
  });
});
