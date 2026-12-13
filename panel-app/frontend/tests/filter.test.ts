import { describe, expect, it } from "vitest";
import { matchesOpportunity, fundingLabel } from "../src/lib/filter";
import type { Opportunity } from "../src/types";

const row: Opportunity = {
  id: "edu-test",
  kind: "education",
  title: "Study in Japan",
  organization: "Government of Japan",
  country: "JP",
  city: "",
  category: "Education",
  levels: ["bachelor", "master"],
  funding_type: "scholarship",
  language: "en",
  deadline: "Varies",
  description: "Official portal",
  official_url: "https://example.com",
  source_name: "Test",
  source_url: "https://example.com",
  last_checked: "2026-12-13",
  verified: true,
};

describe("matchesOpportunity", () => {
  it("matches by country and level", () => {
    expect(matchesOpportunity(row, "", "JP", "master", "")).toBe(true);
    expect(matchesOpportunity(row, "", "US", "", "")).toBe(false);
  });

  it("matches by query and funding", () => {
    expect(matchesOpportunity(row, "japan", "", "", "scholarship")).toBe(true);
    expect(matchesOpportunity(row, "japan", "", "", "salary")).toBe(false);
  });

  it("returns all when filters empty", () => {
    expect(matchesOpportunity(row)).toBe(true);
  });
});

describe("fundingLabel", () => {
  it("translates known funding types", () => {
    expect(fundingLabel("scholarship")).toBe("Təqaüd");
    expect(fundingLabel("custom")).toBe("custom");
  });
});
