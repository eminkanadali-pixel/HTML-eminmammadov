import { computed, ref } from "vue";

export type ThemeMode = "light" | "dark" | "system";
export type ThemeAccent = "amber" | "indigo" | "ocean" | "emerald" | "rose";

const THEME_KEY = "panel2_theme";
const MODE_KEY = "panel2_theme_mode";
const ACCENT_KEY = "panel2_accent";
export const THEME_ACCENTS: readonly ThemeAccent[] = [
  "amber",
  "indigo",
  "ocean",
  "emerald",
  "rose",
];

const mode = ref<ThemeMode>("dark");
const accent = ref<ThemeAccent>("amber");
const systemLight = ref(false);
let mediaBound = false;

function resolveLight(): boolean {
  if (mode.value === "system") return systemLight.value;
  return mode.value === "light";
}

const isLight = computed(() => resolveLight());

function normalizeAccent(value: string | null): ThemeAccent {
  if (value === "violet") return "indigo";
  return THEME_ACCENTS.includes(value as ThemeAccent) ? (value as ThemeAccent) : "amber";
}

function apply() {
  if (typeof document === "undefined") return;
  const theme = resolveLight() ? "light" : "dark";
  document.body.classList.toggle("light", resolveLight());
  document.body.dataset.theme = theme;
  document.body.dataset.accent = accent.value;
  const root = document.documentElement;
  root.dataset.theme = theme;
  root.dataset.accent = accent.value;
  if (accent.value === "amber") root.removeAttribute("data-ac");
  else root.dataset.ac = accent.value;
  try {
    localStorage.setItem(THEME_KEY, theme);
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
    accent.value = normalizeAccent(localStorage.getItem(ACCENT_KEY));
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
    accent.value = normalizeAccent(next);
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
