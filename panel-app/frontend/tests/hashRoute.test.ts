import { describe, expect, it } from "vitest";
import { hashForTab, tabFromHash } from "@/composables/useHashRoute";

const tabs = ["home", "all", "abroad_jobs"];

describe("tabFromHash", () => {
  it("parses known tabs", () => {
    expect(tabFromHash("#/all", tabs)).toBe("all");
    expect(tabFromHash("#abroad_jobs", tabs)).toBe("abroad_jobs");
  });

  it("ignores empty and unknown hashes", () => {
    expect(tabFromHash("", tabs)).toBeNull();
    expect(tabFromHash("#/nope", tabs)).toBeNull();
    expect(tabFromHash("#", tabs)).toBeNull();
  });
});

describe("hashForTab", () => {
  it("formats hash", () => {
    expect(hashForTab("home")).toBe("#/home");
  });
});
