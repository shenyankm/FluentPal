import { describe, expect, it } from "vitest";

import { wsUrl } from "@/lib/api";

describe("wsUrl", () => {
  it("converts the configured HTTP API base to a WebSocket URL", () => {
    expect(wsUrl("/ws/practice/session-1", "token value")).toBe(
      "ws://localhost:8000/ws/practice/session-1?token=token%20value",
    );
  });
});
