import { afterEach, describe, expect, it, vi } from "vitest";

import { fetchBackendHealth } from "../lib/api";

const payload = {
  status: "ok",
  service: "platform-backend",
  version: "0.1.0",
  environment: "development",
  time: "2026-12-13T10:00:00Z",
  checks: { database: "ok", redis: "ok" },
};

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("fetchBackendHealth", () => {
  it("calls /api/health/ and returns JSON", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => payload,
    });
    vi.stubGlobal("fetch", fetchMock);

    const result = await fetchBackendHealth();

    expect(result).toEqual(payload);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock.mock.calls[0][0]).toContain("/api/health/");
    expect(fetchMock.mock.calls[0][1]).toMatchObject({ cache: "no-store" });
  });

  it("throws a clear error on non-200 backend response", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({ ok: false, status: 503 }),
    );

    await expect(fetchBackendHealth()).rejects.toThrow("Backend HTTP 503");
  });
});
