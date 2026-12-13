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
  employment_type: "Full-time",
  visa_sponsorship: "Yes (varies)",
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

  it("matches by language, employment and visa", () => {
    expect(matchesOpportunity(row, "", "", "", "", "en", "Full-time", "Yes (varies)")).toBe(true);
    expect(matchesOpportunity(row, "", "", "", "", "ja", "", "")).toBe(false);
  });

  it("returns all when filters empty", () => {
    expect(matchesOpportunity(row)).toBe(true);
  });

  it("filters unverified rows when verified is requested", () => {
    expect(matchesOpportunity(row, "", "", "", "", "", "", "", "", true)).toBe(true);
    const unverified: Opportunity = { ...row, verified: false };
    expect(matchesOpportunity(unverified, "", "", "", "", "", "", "", "", true)).toBe(false);
  });

  it("filters by deadline window", () => {
    const soon = new Date();
    soon.setDate(soon.getDate() + 3);
    const iso = soon.toISOString().slice(0, 10);
    const dated: Opportunity = { ...row, deadline: iso };
    expect(matchesOpportunity(dated, "", "", "", "", "", "", "", "", false, 7)).toBe(true);
    expect(matchesOpportunity(dated, "", "", "", "", "", "", "", "", false, 1)).toBe(false);
    expect(matchesOpportunity(row, "", "", "", "", "", "", "", "", false, 7)).toBe(false);
  });
});

describe("fundingLabel", () => {
  it("translates known funding types", () => {
    expect(fundingLabel("scholarship")).toBe("Təqaüd");
    expect(fundingLabel("custom")).toBe("custom");
  });
});
