import { onMounted, onUnmounted, watch, type Ref } from "vue";
import { hashPath } from "@/lib/urlState";

/** `#/all` → `all`; naməlum hash → null. */
export function tabFromHash(hash: string, ids: readonly string[]): string | null {
  const raw = hashPath(hash);
  return ids.includes(raw) ? raw : null;
}

export function hashForTab(id: string): string {
  return `#/${id}`;
}

/** Aktiv tab-ı URL hash-i ilə sinxronlaşdırır (deep link + geri/irəli). */
export function useHashRoute(active: Ref<string>, ids: readonly string[]) {
  function writeHash() {
    if (typeof window === "undefined") return;
    const target = hashForTab(active.value);
    if (window.location.hash !== target) {
      window.history.pushState({ tab: active.value }, "", target);
    }
  }

  function readHash() {
    if (typeof window === "undefined") return;
    const tab = tabFromHash(window.location.hash, ids);
    if (tab && tab !== active.value) active.value = tab;
  }

  function onPopState() {
    readHash();
  }

  onMounted(() => {
    const initial = tabFromHash(window.location.hash, ids);
    if (initial) active.value = initial;
    else writeHash();
    window.addEventListener("popstate", onPopState);
    window.addEventListener("hashchange", onPopState);
  });

  onUnmounted(() => {
    window.removeEventListener("popstate", onPopState);
    window.removeEventListener("hashchange", onPopState);
  });

  watch(active, writeHash);
}
