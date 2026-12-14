import { ref } from "vue";
import { ApiError, getCounts, getHealth, runUpdate } from "@/api/client";
import type { Counts, Health } from "@/types";

export function useMeta(options: { onAuthLost?: () => void } = {}) {
  const counts = ref<Counts>({});
  const health = ref<Health | null>(null);
  const apiError = ref("");
  const updating = ref(false);
  const updateMsg = ref("");
  let clearTimer: ReturnType<typeof setTimeout> | null = null;

  async function loadMeta() {
    try {
      const [countData, healthData] = await Promise.all([getCounts(), getHealth()]);
      counts.value = countData.counts;
      health.value = healthData;
      apiError.value = "";
    } catch (cause) {
      const message = cause instanceof ApiError ? cause.message : "API əlçatmaz";
      apiError.value = message;
      if (cause instanceof ApiError && cause.isAuth) options.onAuthLost?.();
    }
  }

  async function refresh(): Promise<boolean> {
    if (updating.value) return false;
    updating.value = true;
    updateMsg.value = "Yenilənir…";
    let changed = false;
    try {
      const result = await runUpdate();
      updateMsg.value = result.ok
        ? `Yeniləndi: ${result.finished || ""}`.trim()
        : `Xəta: ${result.error || "naməlum"}`;
      await loadMeta();
      changed = true;
    } catch (cause) {
      updateMsg.value = cause instanceof ApiError ? cause.message : "Yeniləmə alınmadı";
    } finally {
      updating.value = false;
      if (clearTimer) clearTimeout(clearTimer);
      clearTimer = setTimeout(() => {
        updateMsg.value = "";
      }, 7000);
    }
    return changed;
  }

  return { counts, health, apiError, updating, updateMsg, loadMeta, refresh };
}
