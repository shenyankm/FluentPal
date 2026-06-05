// @vitest-environment jsdom

import { afterEach, describe, expect, it, vi } from "vitest";

import { sendPracticeTurn, wsUrl } from "@/lib/api";

describe("wsUrl", () => {
  it("converts the configured HTTP API base to a WebSocket URL", () => {
    expect(wsUrl("/ws/practice/session-1", "token value")).toBe(
      "ws://localhost:8000/ws/practice/session-1?token=token%20value",
    );
  });
});

describe("sendPracticeTurn", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.clear();
  });

  it("posts fallback text turns to the practice turn endpoint", async () => {
    const practiceTurn = {
      user_turn: { id: "turn-user", session_id: "session-1", turn_index: 1, speaker: "user", text: "I want improve my English.", latency_ms: null, created_at: "2026-06-06T00:00:00Z" },
      ai_turn: { id: "turn-ai", session_id: "session-1", turn_index: 2, speaker: "ai", text: "Try one specific result.", latency_ms: null, created_at: "2026-06-06T00:00:01Z" },
      correction: {
        id: "correction-1",
        session_id: "session-1",
        turn_id: "turn-user",
        error_type: "expression",
        severity: 2,
        original: "I want improve my English.",
        corrected: "I want to improve my English.",
        better_expression: "I am working on improving my spoken English.",
        explanation_zh: "want 后面通常接 to do。",
        practice_sentence: "I want to improve my English.",
        should_interrupt: false,
        status: "open",
      },
    };
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ code: 200, message: "ok", data: practiceTurn }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    window.localStorage.setItem("fluentpal_token", "token-value");

    await expect(sendPracticeTurn("session-1", "I want improve my English.")).resolves.toEqual(practiceTurn);

    expect(fetchMock).toHaveBeenCalledWith(
      "http://localhost:8000/api/v1/practice/sessions/session-1/turns",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ speaker: "user", text: "I want improve my English." }),
        headers: expect.objectContaining({
          Authorization: "Bearer token-value",
          "Content-Type": "application/json",
        }),
      }),
    );
  });
});
