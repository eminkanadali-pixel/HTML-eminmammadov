import { describe, expect, it } from "vitest";
import { mergePayloads, type SyncPayload } from "@/composables/useSync";
import type { StarEntry } from "@/api/client";

const item = (uid: string): StarEntry => ({
  uid,
  kind: "jobs_az",
  title: `Vakansiya ${uid}`,
  url: `https://example.com/${uid}`,
  source: "Test",
});

function empty(): SyncPayload {
  return { version: 1, updated: "", stars: {}, statuses: {}, reads: {} };
}

describe("sync merge", () => {
  it("yeni timestamp qalib gəlir və tombstone silir", () => {
    const local = empty();
    local.stars.a = { ts: 200, item: null };
    local.statuses.a = { ts: 100, value: "cv" };
    local.reads.z = { ts: 50, value: "1" };

    const remote = empty();
    remote.stars.a = { ts: 100, item: item("a") };
    remote.stars.b = { ts: 300, item: item("b") };
    remote.statuses.a = { ts: 200, value: "reply" };

    const merged = mergePayloads(local, remote);
    expect(merged.stars.a).toEqual({ ts: 200, item: null });
    expect(merged.stars.b?.ts).toBe(300);
    expect(merged.statuses.a).toEqual({ ts: 200, value: "reply" });
    expect(merged.reads.z).toEqual({ ts: 50, value: "1" });
  });

  it("bərabər timestamp-də lokal qorunur və birləşmə bütün açarları saxlayır", () => {
    const local = empty();
    local.stars.a = { ts: 100, item: item("a-local") };
    const remote = empty();
    remote.stars.a = { ts: 100, item: item("a-remote") };
    remote.statuses.q = { ts: 10, value: "interview" };

    const merged = mergePayloads(local, remote);
    expect(merged.stars.a?.item).toMatchObject({ title: "Vakansiya a-local" });
    expect(merged.statuses.q).toEqual({ ts: 10, value: "interview" });
    expect(Object.keys(merged.stars)).toEqual(["a"]);
  });

  it("status tombstone köhnə statusu üzür", () => {
    const local = empty();
    local.statuses.x = { ts: 500, value: "" };
    const remote = empty();
    remote.statuses.x = { ts: 400, value: "cv" };
    const merged = mergePayloads(local, remote);
    expect(merged.statuses.x).toEqual({ ts: 500, value: "" });
  });
});
