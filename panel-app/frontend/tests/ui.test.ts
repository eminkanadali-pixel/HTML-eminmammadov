import { describe, expect, it } from "vitest";
import { itemDeadlineInfo } from "@/lib/dates";
import { addDays, dateKey, monthMatrix, parseDay, startOfWeek } from "@/lib/calendar";

describe("itemDeadlineInfo", () => {
  const today = new Date(2026, 11, 15);
  it("rəng tonlarını gün sayına görə təyin edir", () => {
    expect(itemDeadlineInfo("2026-12-15", today)).toMatchObject({ tone: "urgent", days: 0 });
    expect(itemDeadlineInfo("2026-12-17", today)).toMatchObject({ tone: "urgent", days: 2 });
    expect(itemDeadlineInfo("2026-12-21", today)).toMatchObject({ tone: "soon", days: 6 });
    expect(itemDeadlineInfo("2026-12-30", today)).toMatchObject({ tone: "ok", days: 15 });
    expect(itemDeadlineInfo("2026-12-10", today)).toMatchObject({ tone: "expired", days: -5 });
  });
  it("boş və yanlış tarix üçün neytral qaytarır", () => {
    expect(itemDeadlineInfo("", today)).toEqual({ tone: "none", label: "", days: null });
    expect(itemDeadlineInfo("sabah", today).tone).toBe("none");
  });
});

describe("calendar helpers", () => {
  it("dateKey lokal tarixi ISO formatına çevirir", () => {
    expect(dateKey(new Date(2026, 0, 5))).toBe("2026-01-05");
  });
  it("parseDay yalnız ISO tarixini qəbul edir", () => {
    expect(dateKey(parseDay("2026-12-15T10:00:00") as Date)).toBe("2026-12-15");
    expect(parseDay("15.12.2026")).toBeNull();
  });
  it("startOfWeek bazar ertəsini qaytarır", () => {
    expect(dateKey(startOfWeek(new Date(2026, 11, 15)))).toBe("2026-12-14");
    expect(dateKey(addDays(new Date(2026, 11, 15), 3))).toBe("2026-12-18");
  });
  it("monthMatrix 42 gün qaytarır və ayın ilk gününü əhatə edir", () => {
    const days = monthMatrix(2026, 11);
    expect(days).toHaveLength(42);
    expect(days.some((day) => dateKey(day) === "2026-12-01")).toBe(true);
  });
});
