export type DeadlineInfo = {
  kind: "none" | "invalid" | "expired" | "today" | "soon" | "later";
  days: number | null;
  label: string;
};

const DAY_MS = 86400000;

/** Deadline nişanı üçün təhlükəsiz hesablama; uydurma tarix yaratmır. */
export function deadlineInfo(deadline: string | undefined, now: Date = new Date()): DeadlineInfo {
  const raw = (deadline || "").trim();
  if (!raw || /^varies$/i.test(raw)) return { kind: "none", days: null, label: "" };
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(raw);
  if (!match) return { kind: "invalid", days: null, label: raw };
  const target = Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3]));
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  const days = Math.round((target - today) / DAY_MS);
  if (days < 0) return { kind: "expired", days, label: "Bitib" };
  if (days === 0) return { kind: "today", days, label: "Son gün" };
  if (days === 1) return { kind: "soon", days, label: "Sabah bitir" };
  if (days <= 7) return { kind: "soon", days, label: `${days} gün qaldı` };
  if (days <= 30) return { kind: "later", days, label: `${days} gün qaldı` };
  return { kind: "later", days, label: raw };
}

/** deadline_checked-dən bu günə qədər keçən gün sayı; tarix yoxdursa null. */
export function daysSince(value: string | undefined, now: Date = new Date()): number | null {
  const raw = (value || "").trim();
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(raw);
  if (!match) return null;
  const target = Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3]));
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  return Math.round((today - target) / DAY_MS);
}

/** deadline_checked 30 gündən köhnədirsə true; tarix yoxdursa nişan göstərilmir. */
export function isDeadlineStale(
  checked: string | undefined,
  now: Date = new Date(),
  maxAgeDays = 30,
): boolean {
  const age = daysSince(checked, now);
  return age !== null && age > maxAgeDays;
}
