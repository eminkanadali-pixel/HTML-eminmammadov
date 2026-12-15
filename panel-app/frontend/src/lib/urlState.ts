export function hashPath(hash: string): string {
  return hash.replace(/^#\/?/, "").split("?")[0].trim();
}

export function readHashQuery(): URLSearchParams {
  if (typeof window === "undefined") return new URLSearchParams();
  const hash = window.location.hash || "";
  const index = hash.indexOf("?");
  return new URLSearchParams(index >= 0 ? hash.slice(index + 1) : "");
}

export function writeHashQuery(
  updates: Record<string, string | number | boolean | undefined | null>,
  replace = true,
) {
  if (typeof window === "undefined") return;
  const hash = window.location.hash || "#/home";
  const [path] = hash.split("?");
  const params = new URLSearchParams(hash.includes("?") ? hash.slice(hash.indexOf("?") + 1) : "");
  for (const [key, raw] of Object.entries(updates)) {
    if (raw === undefined || raw === null || raw === "") params.delete(key);
    else params.set(key, String(raw));
  }
  const qs = params.toString();
  const url = qs ? `${path}?${qs}` : path;
  const current = `${window.location.pathname}${window.location.search}${window.location.hash}`;
  if (current === `${window.location.pathname}${window.location.search}${url}`) return;
  if (replace) window.history.replaceState(window.history.state, "", url);
  else window.history.pushState(window.history.state, "", url);
}
