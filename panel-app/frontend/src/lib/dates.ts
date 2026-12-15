export type DeadlineInfo = {
  kind: "none" | "invalid" | "expired" | "today" | "soon" | "later";
  days: number | null;
  label: string;
};

const DAY_MS = 86400000;

const AZ_MONTHS = [
  "yanvar",
  "fevral",
  "mart",
  "aprel",
  "may",
  "iyun",
  "iyul",
  "avqust",
  "sentyabr",
  "oktyabr",
  "noyabr",
  "dekabr",
];

/**
 * "13 dekabr 2026" formatı. Brauzerin ICU/locale dəstəyindən asılı deyil
 * (bəzi brauzerlərdə `toLocaleDateString("az-AZ")` → "2026 M12 13" verir).
 */
export function formatDateLong(value: Date | string = new Date()): string {
  if (value instanceof Date) {
    if (Number.isNaN(value.getTime())) return "";
    return `${value.getDate()} ${AZ_MONTHS[value.getMonth()]} ${value.getFullYear()}`;
  }
  const raw = (value || "").trim();
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(raw);
  if (!match) return raw;
  const month = Number(match[2]) - 1;
  if (month < 0 || month > 11) return raw;
  return `${Number(match[3])} ${AZ_MONTHS[month]} ${match[1]}`;
}

const AZ_WEEKDAYS = [
  "bazar",
  "bazar ertəsi",
  "çərşənbə axşamı",
  "çərşənbə",
  "cümə axşamı",
  "cümə",
  "şənbə",
];

function capitalize(value: string): string {
  return value ? value.charAt(0).toLocaleUpperCase("az") + value.slice(1) : value;
}

/** "Çərşənbə axşamı, 15 dekabr 2026" formatı (ICU-dan asılı deyil). */
export function formatDateFull(value: Date = new Date()): string {
  if (Number.isNaN(value.getTime())) return "";
  return `${capitalize(AZ_WEEKDAYS[value.getDay()])}, ${formatDateLong(value)}`;
}

/** "dekabr 2026" / "Dekabr 2026" ay başlığı. */
export function formatMonthYear(value: Date = new Date(), cap = true): string {
  if (Number.isNaN(value.getTime())) return "";
  const text = `${AZ_MONTHS[value.getMonth()]} ${value.getFullYear()}`;
  return cap ? capitalize(text) : text;
}

/** "YYYY-MM-DD" üçün gün sayı (bu gün = 0). */
export function daysUntil(day: string, now: Date = new Date()): number | null {
  const raw = (day || "").slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(raw)) return null;
  const target = Date.UTC(
    Number(raw.slice(0, 4)),
    Number(raw.slice(5, 7)) - 1,
    Number(raw.slice(8, 10)),
  );
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
  return Math.round((target - today) / DAY_MS);
}

/** "YYYY-MM-DD HH:mm" və ya ISO tarix üçün az-AZ nisbi vaxt. */
export function formatRelative(value: string | undefined, now: Date = new Date()): string {
  const raw = (value || "").trim();
  if (!raw) return "";
  const match = /^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2}))?/.exec(raw);
  if (!match) return raw;
  const date = new Date(
    Number(match[1]),
    Number(match[2]) - 1,
    Number(match[3]),
    Number(match[4] || 0),
    Number(match[5] || 0),
  );
  if (Number.isNaN(date.getTime())) return raw;
  const diff = Math.max(0, now.getTime() - date.getTime());
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return "indi";
  if (mins < 60) return `${mins} dəq əvvəl`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours} saat əvvəl`;
  const days = Math.floor(hours / 24);
  if (days === 1) return "dünən";
  if (days < 30) return `${days} gün əvvəl`;
  return formatDateLong(raw);
}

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

export type DeadlineTone = "ok" | "soon" | "urgent" | "expired" | "none";
export type ItemDeadline = { tone: DeadlineTone; label: string; days: number | null };

/** Elanın son tarixindən qalan günlərə görə rəng tonu (yaşıl/sarı/qırmızı). */
export function itemDeadlineInfo(value?: string | null, today = new Date()): ItemDeadline {
  const raw = String(value || "")
    .trim()
    .slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(raw)) return { tone: "none", label: "", days: null };
  const target = new Date(
    Number(raw.slice(0, 4)),
    Number(raw.slice(5, 7)) - 1,
    Number(raw.slice(8, 10)),
  );
  const base = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  const days = Math.round((target.getTime() - base.getTime()) / 86400000);
  if (Number.isNaN(days)) return { tone: "none", label: "", days: null };
  if (days < 0) return { tone: "expired", label: "Bitib", days };
  if (days === 0) return { tone: "urgent", label: "Bu gün", days };
  if (days <= 3) return { tone: "urgent", label: `${days} gün qalıb`, days };
  if (days <= 7) return { tone: "soon", label: `${days} gün qalıb`, days };
  return { tone: "ok", label: `${days} gün qalıb`, days };
}
