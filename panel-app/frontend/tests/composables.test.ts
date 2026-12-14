// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { StarEntry } from "@/api/client";
import type { Item } from "@/types";

const mocks = vi.hoisted(() => ({
  postState: vi.fn(() => Promise.resolve({ ok: true })),
  getState: vi.fn(() => Promise.resolve({ ok: true, state: {}, items: [] })),
  getAuthStatus: vi.fn(() => Promise.resolve({ required: true, authenticated: false })),
  logout: vi.fn(() => Promise.resolve({ ok: true })),
  getCounts: vi.fn(() => Promise.resolve({ ok: true, counts: { all: { total: 5, new: 1 } } })),
  getHealth: vi.fn(() =>
    Promise.resolve({
      status: "ok",
      service: "panel-app",
      version: "1",
      database: "ok",
      generated_at: "2026-12-14 12:00",
      opportunities: 0,
    }),
  ),
  runUpdate: vi.fn(() => Promise.resolve({ ok: true, finished: "12:00" })),
}));

const syncMocks = vi.hoisted(() => ({
  bindSync: vi.fn(),
  markSyncDirty: vi.fn(),
  syncNow: vi.fn(() => Promise.resolve()),
}));

vi.mock("@/api/client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/api/client")>();
  return { ...actual, ...mocks };
});

vi.mock("@/composables/useSync", () => syncMocks);

import { ApiError } from "@/api/client";
import { useAuth } from "@/composables/useAuth";
import { useMeta } from "@/composables/useMeta";
import { usePanelState } from "@/composables/usePanelState";

const starItem: StarEntry = {
  uid: "u1",
  kind: "jobs_az",
  title: "Frontend Developer",
  url: "https://example.com/1",
  source: "Test",
};

const plainItem: Item = {
  uid: "u2",
  kind: "jobs_az",
  title: "Backend Developer",
  url: "https://example.com/2",
  source: "Test",
};

function memoryStorage(): Storage {
  const data = new Map<string, string>();
  return {
    get length() {
      return data.size;
    },
    clear: () => data.clear(),
    getItem: (key: string) => data.get(key) ?? null,
    key: (index: number) => Array.from(data.keys())[index] ?? null,
    removeItem: (key: string) => {
      data.delete(key);
    },
    setItem: (key: string, value: string) => {
      data.set(key, String(value));
    },
  };
}

beforeEach(() => {
  vi.stubGlobal("localStorage", memoryStorage());
  vi.clearAllMocks();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("usePanelState", () => {
  it("ulduz əlavə edir, silir və lokal saxlayır", () => {
    const state = usePanelState();
    state.loadLocal();
    state.toggleStar(starItem);
    expect(state.stars.value.u1?.title).toBe("Frontend Developer");
    expect(state.starList.value).toHaveLength(1);
    expect(state.starredIds.value.has("u1")).toBe(true);
    expect(mocks.postState).toHaveBeenCalledWith("u1", "star", "1", starItem);
    expect(syncMocks.markSyncDirty).toHaveBeenCalledWith("stars", "u1");
    expect(JSON.parse(localStorage.getItem("panel2_stars_v1") || "{}").u1.title).toBe(
      "Frontend Developer",
    );

    state.toggleStar(starItem);
    expect(state.stars.value.u1).toBeUndefined();
    expect(mocks.postState).toHaveBeenLastCalledWith("u1", "star", "0", undefined);
  });

  it("status dövr edir və callback çağırır", () => {
    const onStatusChanged = vi.fn();
    const state = usePanelState({ onStatusChanged });
    state.cycleStatus(plainItem);
    expect(state.statuses.value.u2).toBe("cv");
    expect(onStatusChanged).toHaveBeenCalledTimes(1);
    expect(syncMocks.markSyncDirty).toHaveBeenCalledWith("statuses", "u2");
    expect(state.dataVersion.value).toBe(1);
  });

  it("oxunmuş işarələyir", () => {
    const state = usePanelState();
    state.markRead(plainItem);
    expect(state.reads.value.u2).toBe("1");
    expect(state.readIds.value.has("u2")).toBe(true);
    state.markRead(plainItem);
    expect(mocks.postState).toHaveBeenCalledTimes(1);
    state.markAllRead([plainItem, { ...plainItem, uid: "u3" }]);
    expect(state.reads.value.u3).toBe("1");
  });

  it("server vəziyyətini birləşdirir", async () => {
    mocks.getState.mockResolvedValueOnce({
      ok: true,
      items: [],
      state: { u5: { status: "interview", read: "1" } },
    } as never);
    localStorage.setItem("panel2_stars_v1", JSON.stringify({ u1: starItem }));
    const state = usePanelState();
    state.loadLocal();
    await state.syncServerState();
    expect(state.statuses.value.u5).toBe("interview");
    expect(state.reads.value.u5).toBe("1");
    expect(mocks.postState).toHaveBeenCalledWith("u1", "star", "1", starItem);
    expect(syncMocks.syncNow).toHaveBeenCalled();
  });
});

describe("useAuth", () => {
  it("giriş tələb olunanda vəziyyəti qurur", async () => {
    const auth = useAuth();
    const ok = await auth.checkAuth();
    expect(ok).toBe(false);
    expect(auth.authRequired.value).toBe(true);
    expect(auth.authed.value).toBe(false);
    expect(auth.authChecking.value).toBe(false);
    auth.markLoggedIn();
    expect(auth.authed.value).toBe(true);
    auth.invalidate();
    expect(auth.authed.value).toBe(false);
  });

  it("çıxış edir", async () => {
    const auth = useAuth();
    auth.markLoggedIn();
    await auth.doLogout();
    expect(mocks.logout).toHaveBeenCalled();
    expect(auth.authed.value).toBe(false);
  });
});

describe("useMeta", () => {
  it("meta məlumatını yükləyir", async () => {
    const meta = useMeta();
    await meta.loadMeta();
    expect(meta.counts.value.all?.total).toBe(5);
    expect(meta.health.value?.status).toBe("ok");
    expect(meta.apiError.value).toBe("");
  });

  it("auth xətasında onAuthLost çağırır", async () => {
    mocks.getCounts.mockRejectedValueOnce(new ApiError(401, "auth_required", "Giriş lazımdır"));
    const onAuthLost = vi.fn();
    const meta = useMeta({ onAuthLost });
    await meta.loadMeta();
    expect(onAuthLost).toHaveBeenCalled();
    expect(meta.apiError.value).toContain("Giriş");
  });

  it("yeniləmə zamanı changed qaytarır", async () => {
    const meta = useMeta();
    const changed = await meta.refresh();
    expect(changed).toBe(true);
    expect(meta.updating.value).toBe(false);
    expect(meta.updateMsg.value).toContain("Yeniləndi");
  });
});
