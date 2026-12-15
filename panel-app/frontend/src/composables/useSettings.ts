import { ref } from "vue";

export type ItemsViewMode = "cards" | "table" | "compact";

const ANIM_KEY = "panel2_animations";
const START_TAB_KEY = "panel2_start_tab";
const VIEW_KEY = "panel2_items_view";

const animations = ref(true);
const startTab = ref("home");
const itemsView = ref<ItemsViewMode>("cards");

function validView(value: string | null): value is ItemsViewMode {
  return value === "cards" || value === "table" || value === "compact";
}

export function useSettings() {
  function readAnimations(): boolean {
    try {
      return localStorage.getItem(ANIM_KEY) !== "off";
    } catch {
      return true;
    }
  }

  function readStartTab(fallback = "home"): string {
    try {
      return localStorage.getItem(START_TAB_KEY) || fallback;
    } catch {
      return fallback;
    }
  }

  function readItemsView(): ItemsViewMode {
    try {
      const stored = localStorage.getItem(VIEW_KEY);
      return validView(stored) ? stored : "cards";
    } catch {
      return "cards";
    }
  }

  function init() {
    animations.value = readAnimations();
    startTab.value = readStartTab();
    itemsView.value = readItemsView();
    applyAnimations();
  }

  function applyAnimations() {
    try {
      document.body.classList.toggle("no-motion", !animations.value);
      if (animations.value) document.documentElement.removeAttribute("data-motion");
      else document.documentElement.setAttribute("data-motion", "off");
    } catch {
      // document əlçatmazsa susdurulur
    }
  }

  function setAnimations(value: boolean) {
    animations.value = value;
    try {
      localStorage.setItem(ANIM_KEY, value ? "on" : "off");
    } catch {
      // localStorage əlçatmazsa susdurulur
    }
    applyAnimations();
  }

  function setStartTab(tab: string) {
    startTab.value = tab;
    try {
      localStorage.setItem(START_TAB_KEY, tab);
    } catch {
      // localStorage əlçatmazsa susdurulur
    }
  }

  function setItemsView(value: ItemsViewMode) {
    itemsView.value = validView(value) ? value : "cards";
    try {
      localStorage.setItem(VIEW_KEY, itemsView.value);
    } catch {
      // localStorage əlçatmazsa susdurulur
    }
  }

  return {
    animations,
    startTab,
    itemsView,
    init,
    setAnimations,
    setStartTab,
    setItemsView,
  };
}
