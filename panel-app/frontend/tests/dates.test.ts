import { describe, expect, it } from "vitest";
import { daysSince, deadlineInfo, formatDateLong, isDeadlineStale } from "@/lib/dates";

const now = new Date(2026, 5, 10); // 2026-06-10 local

describe("formatDateLong", () => {
  it("formats a Date with Azerbaijani month names", () => {
    expect(formatDateLong(now)).toBe("10 iyun 2026");
    expect(formatDateLong(new Date(2026, 11, 13))).toBe("13 dekabr 2026");
  });

  it("formats ISO strings without relying on browser locale", () => {
    expect(formatDateLong("2027-01-06")).toBe("6 yanvar 2027");
    expect(formatDateLong("2026-12-13 18:19")).toBe("13 dekabr 2026");
  });

  it("returns empty or raw text for invalid input", () => {
    expect(formatDateLong("")).toBe("");
    expect(formatDateLong("Varies")).toBe("Varies");
    expect(formatDateLong(new Date("not-a-date"))).toBe("");
  });
});

describe("deadlineInfo", () => {
  it("handles empty and Varies", () => {
    expect(deadlineInfo("", now).kind).toBe("none");
    expect(deadlineInfo("Varies", now).kind).toBe("none");
    expect(deadlineInfo("varies", now).days).toBeNull();
  });

  it("rejects non-ISO text without inventing a date", () => {
    const info = deadlineInfo("Bax: rəsmi sayt", now);
    expect(info.kind).toBe("invalid");
    expect(info.days).toBeNull();
    expect(info.label).toBe("Bax: rəsmi sayt");
  });

  it("flags today and near deadlines", () => {
    expect(deadlineInfo("2026-06-10", now)).toMatchObject({ kind: "today", days: 0 });
    expect(deadlineInfo("2026-06-11", now)).toMatchObject({ kind: "soon", days: 1 });
    expect(deadlineInfo("2026-06-15", now)).toMatchObject({ kind: "soon", days: 5 });
    expect(deadlineInfo("2026-06-15", now).label).toBe("5 gün qaldı");
  });

  it("flags later, expired and far dates", () => {
    expect(deadlineInfo("2026-06-25", now)).toMatchObject({ kind: "later", days: 15 });
    expect(deadlineInfo("2026-05-01", now).kind).toBe("expired");
    expect(deadlineInfo("2027-01-01", now)).toMatchObject({ kind: "later", days: 205 });
    expect(deadlineInfo("2027-01-01", now).label).toBe("2027-01-01");
  });
});

describe("daysSince / isDeadlineStale", () => {
  it("counts days since a check date", () => {
    expect(daysSince("2026-06-10", now)).toBe(0);
    expect(daysSince("2026-06-05", now)).toBe(5);
    expect(daysSince("2026-07-01", now)).toBe(-21);
  });

  it("returns null for missing or non-ISO input", () => {
    expect(daysSince("", now)).toBeNull();
    expect(daysSince(undefined, now)).toBeNull();
    expect(daysSince("Varies", now)).toBeNull();
  });

  it("marks stale after 30 days; unknown dates are not flagged on cards", () => {
    expect(isDeadlineStale("2026-06-10", now)).toBe(false);
    expect(isDeadlineStale("2026-05-11", now)).toBe(false); // 30 days
    expect(isDeadlineStale("2026-05-10", now)).toBe(true); // 31 days
    expect(isDeadlineStale(undefined, now)).toBe(false);
    expect(isDeadlineStale("2026-05-10", now, 60)).toBe(false);
  });
});
