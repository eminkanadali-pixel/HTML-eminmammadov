export const STORAGE_KEYS = {
  stars: "panel2_stars_v1",
  statuses: "panel2_statuses_v1",
  reads: "panel2_reads_v1",
} as const;

export function readLocal<T>(key: string, fallback: T): T {
  try {
    const raw = globalThis.localStorage?.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

export function writeLocal(key: string, value: unknown): void {
  try {
    globalThis.localStorage?.setItem(key, JSON.stringify(value));
  } catch {
    // localStorage əlçatmazsa (private mode) susdurulur
  }
}
