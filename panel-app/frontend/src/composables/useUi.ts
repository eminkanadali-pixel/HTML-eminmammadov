import { computed, ref } from "vue";

export type ThemeMode = "light" | "dark" | "system";
export type ThemeAccent = "violet" | "ocean" | "emerald" | "amber" | "rose";

const THEME_KEY = "panel2_theme";
const MODE_KEY = "panel2_theme_mode";
const ACCENT_KEY = "panel2_accent";
export const THEME_ACCENTS: readonly ThemeAccent[] = [
  "violet",
  "ocean",
  "emerald",
  "amber",
  "rose",
];

const mode = ref<ThemeMode>("dark");
const accent = ref<ThemeAccent>("violet");
const systemLight = ref(false);
let mediaBound = false;

function resolveLight(): boolean {
  if (mode.value === "system") return systemLight.value;
  return mode.value === "light";
}

const isLight = computed(() => resolveLight());

function apply() {
  if (typeof document === "undefined") return;
  document.body.classList.toggle("light", resolveLight());
  document.body.dataset.theme = resolveLight() ? "light" : "dark";
  document.body.dataset.accent = accent.value;
  try {
    localStorage.setItem(THEME_KEY, resolveLight() ? "light" : "dark");
    localStorage.setItem(MODE_KEY, mode.value);
    localStorage.setItem(ACCENT_KEY, accent.value);
  } catch {
    // localStorage əlçatmazsa susdurulur
  }
}

export function useTheme() {
  function init() {
    let storedMode = localStorage.getItem(MODE_KEY);
    if (storedMode !== "light" && storedMode !== "dark" && storedMode !== "system") {
      storedMode = localStorage.getItem(THEME_KEY) === "light" ? "light" : "dark";
    }
    mode.value = storedMode as ThemeMode;
    const storedAccent = localStorage.getItem(ACCENT_KEY);
    accent.value = THEME_ACCENTS.includes(storedAccent as ThemeAccent)
      ? (storedAccent as ThemeAccent)
      : "violet";
    if (typeof window !== "undefined" && window.matchMedia) {
      const media = window.matchMedia("(prefers-color-scheme: light)");
      systemLight.value = media.matches;
      if (!mediaBound) {
        mediaBound = true;
        media.addEventListener("change", (event) => {
          systemLight.value = event.matches;
          if (mode.value === "system") apply();
        });
      }
    }
    apply();
  }

  function setMode(next: ThemeMode) {
    mode.value = next;
    apply();
  }

  function setAccent(next: ThemeAccent) {
    accent.value = THEME_ACCENTS.includes(next) ? next : "violet";
    apply();
  }

  function toggle() {
    setMode(resolveLight() ? "dark" : "light");
  }

  return { isLight, mode, accent, init, toggle, setMode, setAccent };
}

const DENSITY_KEY = "panel2_density";
const density = ref<"comfortable" | "compact">("comfortable");

export function useDensity() {
  function apply() {
    document.body.classList.toggle("compact", density.value === "compact");
    localStorage.setItem(DENSITY_KEY, density.value);
  }

  function init() {
    density.value = localStorage.getItem(DENSITY_KEY) === "compact" ? "compact" : "comfortable";
    apply();
  }

  function toggle() {
    density.value = density.value === "compact" ? "comfortable" : "compact";
    apply();
  }

  function set(next: "comfortable" | "compact") {
    density.value = next === "compact" ? "compact" : "comfortable";
    apply();
  }

  return { density, init, toggle, set };
}
