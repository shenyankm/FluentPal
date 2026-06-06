import { describe, expect, it } from "vitest";

import { visibleNavItems } from "@/components/app-shell";

describe("visibleNavItems", () => {
  it("hides admin navigation for missing and learner roles", () => {
    expect(visibleNavItems(null).some((item) => item.href === "/admin")).toBe(false);
    expect(visibleNavItems("user").some((item) => item.href === "/admin")).toBe(false);
  });

  it("shows admin navigation for administrator roles", () => {
    expect(visibleNavItems("admin").some((item) => item.href === "/admin")).toBe(true);
  });
});
