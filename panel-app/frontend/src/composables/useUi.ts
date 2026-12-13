import { ref } from "vue";

const THEME_KEY = "panel2_theme";

export function useTheme() {
  const isLight = ref(false);

  function apply() {
    document.body.classList.toggle("light", isLight.value);
    localStorage.setItem(THEME_KEY, isLight.value ? "light" : "dark");
  }

  function init() {
    isLight.value = localStorage.getItem(THEME_KEY) === "light";
    apply();
  }

  function toggle() {
    isLight.value = !isLight.value;
    apply();
  }

  return { isLight, init, toggle };
}

const DENSITY_KEY = "panel2_density";

export function useDensity() {
  const density = ref<"comfortable" | "compact">("comfortable");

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

  return { density, init, toggle };
}
