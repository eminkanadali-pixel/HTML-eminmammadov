import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { staticRequest } from "@/api/static";
import type { Item } from "@/types";

const ITEMS: Item[] = [
  {
    uid: "a1",
    kind: "news_tech",
    title: "Yeni AI modeli",
    url: "https://example.com/a1",
    source: "TechCrunch",
    company: "TechCrunch",
    tags: "ai",
    published_ts: 5000,
    is_new: 1,
  },
  {
    uid: "a2",
    kind: "news_tech",
    title: "Bulud xidməti",
    url: "https://example.com/a2",
    source: "The Verge",
    tags: "cloud",
    published_ts: 3000,
    is_new: 0,
  },
  {
    uid: "b1",
    kind: "jobs_remote",
    title: "Python backend",
    url: "https://example.com/b1",
    source: "RemoteOK",
    tags: "python",
    published_ts: 4000,
    is_new: 1,
  },
];

function jsonResponse(payload: unknown, status = 200): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

beforeEach(() => {
  vi.stubGlobal("window", { location: { origin: "http://localhost" } });
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("items.json")) return jsonResponse({ ok: true, items: ITEMS });
      if (url.endsWith("counts.json")) {
        return jsonResponse({ ok: true, counts: { all: { total: 3, new: 2 } } });
      }
      return jsonResponse({ detail: "not found" }, 404);
    }),
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("statik API", () => {
  it("auth tələb etmir", async () => {
    const status = await staticRequest<{ required: boolean; authenticated: boolean }>(
      "/api/auth/status",
    );
    expect(status).toEqual({ required: false, authenticated: true });
  });

  it("kind üzrə süzgəc və limit tətbiq edir", async () => {
    const data = await staticRequest<{ items: Item[] }>("/api/items?kind=news_tech&limit=1");
    expect(data.items).toHaveLength(1);
    expect(data.items[0].uid).toBe("a1");
  });

  it("axtarış, yalnız yeni və offset işləyir", async () => {
    const search = await staticRequest<{ items: Item[] }>("/api/items?q=python");
    expect(search.items.map((i) => i.uid)).toEqual(["b1"]);

    const fresh = await staticRequest<{ items: Item[] }>("/api/items?new=true");
    expect(fresh.items.map((i) => i.uid)).toEqual(["a1", "b1"]);

    const paged = await staticRequest<{ items: Item[] }>("/api/items?offset=1&limit=1");
    expect(paged.items.map((i) => i.uid)).toEqual(["b1"]);
  });

  it("naməlum endpoint xəta verir", async () => {
    await expect(staticRequest("/api/naməlum")).rejects.toThrow("naməlum endpoint");
  });
});
