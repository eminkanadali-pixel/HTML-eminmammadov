import { describe, expect, it } from "vitest";
import { deadlineInfo } from "@/lib/dates";

const now = new Date(2026, 5, 10); // 2026-06-10 local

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
