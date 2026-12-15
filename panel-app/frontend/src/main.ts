import { createApp } from "vue";
import App from "./App.vue";
import "./styles/main.css";
import "./styles/layout.css";
import "./styles/components.css";
import "./styles/views.css";
import "./styles/ui.css";

createApp(App).mount("#app");

if (import.meta.env.PROD && "serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker
      .register(`${import.meta.env.BASE_URL}sw.js`)
      .then((registration) => {
        registration.addEventListener("updatefound", () => {
          const worker = registration.installing;
          worker?.addEventListener("statechange", () => {
            if (worker.state === "installed" && navigator.serviceWorker.controller) {
              window.dispatchEvent(new CustomEvent("panel:sw-updated"));
            }
          });
        });
      })
      .catch(() => {
        // Service worker dəstəklənmirsə (və ya bloklanıbsa) susdurulur
      });
  });
}
