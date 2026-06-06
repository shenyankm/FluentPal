import { describe, expect, it } from "vitest";

import { dimensionLabel, humanizeDimensionKey } from "@/components/ReportView";
import { messages, type TranslationKey } from "@/i18n";

function translator(locale: "en-US" | "zh-CN") {
  return (key: TranslationKey) => messages[locale][key] ?? key;
}

describe("dimensionLabel", () => {
  it("localizes the task_completion dimension in English", () => {
    expect(dimensionLabel("task_completion", translator("en-US"))).toBe("Task completion");
  });

  it("localizes the task_completion dimension in Chinese", () => {
    expect(dimensionLabel("task_completion", translator("zh-CN"))).toBe("任务完成度");
  });

  it("localizes the five original dimensions", () => {
    const t = translator("en-US");
    expect(dimensionLabel("pronunciation", t)).toBe("Pronunciation");
    expect(dimensionLabel("fluency", t)).toBe("Fluency");
    expect(dimensionLabel("grammar", t)).toBe("Grammar");
    expect(dimensionLabel("vocabulary", t)).toBe("Vocabulary");
    expect(dimensionLabel("interaction", t)).toBe("Interaction");
  });

  it("humanizes unknown snake_case keys instead of rendering the raw key", () => {
    const t = translator("en-US");
    expect(dimensionLabel("discourse_management", t)).toBe("Discourse Management");
    expect(dimensionLabel("coherence", t)).toBe("Coherence");
  });
});

describe("humanizeDimensionKey", () => {
  it("converts snake_case to Title Case", () => {
    expect(humanizeDimensionKey("task_completion")).toBe("Task Completion");
  });

  it("collapses repeated separators and trims surrounding whitespace", () => {
    expect(humanizeDimensionKey("  lexical__range ")).toBe("Lexical Range");
  });

  it("returns an empty string for an empty key", () => {
    expect(humanizeDimensionKey("")).toBe("");
  });
});
