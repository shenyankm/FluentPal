import { describe, expect, it } from "vitest";

import { buildSessionPayload, defaultSessionConfig, wsUrl } from "@/lib/api";
import type { Scenario } from "@/types/api";

describe("wsUrl", () => {
  it("converts the configured HTTP API base to a WebSocket URL", () => {
    expect(wsUrl("/ws/practice/session-1", "token value")).toBe(
      "ws://localhost:8000/ws/practice/session-1?token=token%20value",
    );
  });

  it("omits the token query when none is supplied so cookie auth is used", () => {
    expect(wsUrl("/ws/practice/session-1")).toBe(
      "ws://localhost:8000/ws/practice/session-1",
    );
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
