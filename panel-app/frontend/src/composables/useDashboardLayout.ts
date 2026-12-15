import { computed, ref } from "vue";

export type WidgetSize = "full" | "half" | "third";
export type WidgetConfig = { id: string; size: WidgetSize; visible: boolean };

const KEY = "panel2_dashboard_widgets_v1";

export const WIDGET_CATALOG: { id: string; title: string; defaultSize: WidgetSize }[] = [
  { id: "radar", title: "Son tarixlər radarı", defaultSize: "half" },
  { id: "liveFeed", title: "Canlı axın", defaultSize: "half" },
  { id: "pipeline", title: "Müraciət boru xətti", defaultSize: "third" },
  { id: "today", title: "Bu gün", defaultSize: "third" },
  { id: "calendar", title: "Təqvim", defaultSize: "third" },
  { id: "focus", title: "Bu gün nə etməliyəm?", defaultSize: "half" },
  { id: "deadlines", title: "Yaxınlaşan son tarixlər", defaultSize: "half" },
  { id: "funnel", title: "Müraciət hunisi", defaultSize: "third" },
  { id: "newItems", title: "Yeni elanlar", defaultSize: "third" },
  { id: "reminders", title: "Xatırlatmalar", defaultSize: "third" },
  { id: "rates", title: "CBAR valyuta məzənnələri", defaultSize: "half" },
  { id: "sources", title: "Mənbə statistikası", defaultSize: "half" },
  { id: "sourceHealth", title: "Mənbə sağlamlığı", defaultSize: "half" },
  { id: "activity", title: "Həftəlik aktivlik", defaultSize: "half" },
  { id: "recommendations", title: "Sənə uyğun vakansiyalar", defaultSize: "half" },
  { id: "companies", title: "Şirkət kataloqu", defaultSize: "half" },
  { id: "dailySummary", title: "Gündəlik xülasə", defaultSize: "half" },
  { id: "runs", title: "Son yenilənmələr", defaultSize: "half" },
  { id: "quick", title: "Sürətli keçidlər", defaultSize: "full" },
];

function defaults(): WidgetConfig[] {
  return WIDGET_CATALOG.map((item) => ({
    id: item.id,
    size: item.defaultSize,
    visible: true,
  }));
}

function read(): WidgetConfig[] {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return defaults();
    const parsed = JSON.parse(raw) as WidgetConfig[];
    if (!Array.isArray(parsed)) return defaults();
    const byId = new Map(parsed.map((w) => [w.id, w]));
    const result: WidgetConfig[] = [];
    for (const item of WIDGET_CATALOG) {
      const stored = byId.get(item.id);
      result.push({
        id: item.id,
        size:
          stored && ["full", "half", "third"].includes(stored.size)
            ? stored.size
            : item.defaultSize,
        visible: stored ? stored.visible !== false : true,
      });
    }
    for (const extra of parsed) {
      if (extra.id === "ai") continue;
      if (!WIDGET_CATALOG.some((item) => item.id === extra.id)) result.push(extra);
    }
    return result;
  } catch {
    return defaults();
  }
}

const widgets = ref<WidgetConfig[]>(typeof window === "undefined" ? defaults() : read());

function persist() {
  try {
    localStorage.setItem(KEY, JSON.stringify(widgets.value));
  } catch {
    // localStorage əlçatmazsa susdurulur
  }
}

export function useDashboardLayout() {
  const visibleWidgets = computed(() => widgets.value.filter((w) => w.visible));

  function reorder(fromId: string, toId: string) {
    if (fromId === toId) return;
    const list = [...widgets.value];
    const from = list.findIndex((w) => w.id === fromId);
    const to = list.findIndex((w) => w.id === toId);
    if (from < 0 || to < 0) return;
    const [moved] = list.splice(from, 1);
    list.splice(to, 0, moved);
    widgets.value = list;
    persist();
  }

  function move(id: string, direction: -1 | 1) {
    const list = [...widgets.value];
    const index = list.findIndex((w) => w.id === id);
    const target = index + direction;
    if (index < 0 || target < 0 || target >= list.length) return;
    // yalnız görünən qonşular arasında dəyiş
    let neighbor = target;
    while (neighbor >= 0 && neighbor < list.length && !list[neighbor].visible)
      neighbor += direction;
    if (neighbor < 0 || neighbor >= list.length) return;
    [list[index], list[neighbor]] = [list[neighbor], list[index]];
    widgets.value = list;
    persist();
  }

  function cycleSize(id: string) {
    const order: WidgetSize[] = ["third", "half", "full"];
    widgets.value = widgets.value.map((w) =>
      w.id === id ? { ...w, size: order[(order.indexOf(w.size) + 1) % order.length] } : w,
    );
    persist();
  }

  function toggleVisible(id: string) {
    widgets.value = widgets.value.map((w) => (w.id === id ? { ...w, visible: !w.visible } : w));
    persist();
  }

  function reset() {
    widgets.value = defaults();
    persist();
  }

  function titleFor(id: string): string {
    return WIDGET_CATALOG.find((w) => w.id === id)?.title || id;
  }

  return { widgets, visibleWidgets, reorder, move, cycleSize, toggleVisible, reset, titleFor };
}
