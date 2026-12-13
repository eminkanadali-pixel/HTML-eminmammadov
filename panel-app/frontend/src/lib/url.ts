export function safeUrl(value: unknown): string {
  const url = String(value ?? "").trim();
  return /^https?:\/\/[^\s"'<>]+$/i.test(url) ? url : "#";
}
