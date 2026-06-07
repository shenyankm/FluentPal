// @vitest-environment jsdom

import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { MetricCard, parseMetric } from "@/components/metric-card";

describe("parseMetric", () => {
  it("preserves the decimal places of a fractional ratio", () => {
    expect(parseMetric("0.1")).toEqual({ number: 0.1, decimalPlaces: 1, suffix: "" });
  });

  it("preserves multi-digit decimals", () => {
    expect(parseMetric("0.96")).toEqual({ number: 0.96, decimalPlaces: 2, suffix: "" });
    expect(parseMetric("1.00")).toEqual({ number: 1, decimalPlaces: 2, suffix: "" });
  });

  it("reports zero decimals for integers", () => {
    expect(parseMetric("82")).toEqual({ number: 82, decimalPlaces: 0, suffix: "" });
  });

  it("keeps a percentage suffix while inferring decimals", () => {
    expect(parseMetric("10%")).toEqual({ number: 10, decimalPlaces: 0, suffix: "%" });
    expect(parseMetric("96.5%")).toEqual({ number: 96.5, decimalPlaces: 1, suffix: "%" });
  });

  it("returns null when the value is not numeric", () => {
    expect(parseMetric("n/a")).toBeNull();
  });
});

describe("MetricCard", () => {
  afterEach(() => {
    cleanup();
  });

  it("renders fractional values without truncating to an integer", () => {
    render(<MetricCard label="Pause" value="0.1" detail="Pause ratio" />);

    expect(screen.getByText("0.1")).toBeTruthy();
    expect(screen.queryByText("0")).toBeNull();
  });

  it("renders percentage ratios with the suffix intact", () => {
    render(<MetricCard label="Intelligibility" value="96%" detail="Intelligibility" />);

    expect(screen.getByText("96%")).toBeTruthy();
  });
});
