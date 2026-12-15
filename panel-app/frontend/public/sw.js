/* Şəxsi Köməkçi 2.0 — service worker (offline app shell + statik JSON keşi) */
const VERSION = "skm-v5";
const SCOPE = new URL("./", self.location).pathname;
const API_FILES = [
  "health.json",
  "counts.json",
  "stats.json",
  "items.json",
  "opportunities.json",
  "opportunity-health.json",
  "meta.json",
  "state.json",
  "status-history.json",
];
const SHELL = [
  SCOPE,
  `${SCOPE}index.html`,
  `${SCOPE}manifest.webmanifest`,
  `${SCOPE}icon.svg`,
  `${SCOPE}icon-192.png`,
  `${SCOPE}icon-512.png`,
  `${SCOPE}apple-touch-icon.png`,
];

async function precache() {
  const cache = await caches.open(VERSION);
  await Promise.all(SHELL.map((url) => cache.add(url).catch(() => {})));
  try {
    const response = await fetch(`${SCOPE}index.html`, { cache: "reload" });
    if (response.ok) {
      const html = await response.text();
      cache.put(`${SCOPE}index.html`, new Response(html, { headers: response.headers }));
      const assets = new Set();
      for (const match of html.matchAll(/(?:src|href)="(?:\.\/)?(assets\/[^"]+)"/g)) {
        assets.add(`${SCOPE}${match[1]}`);
      }
      await Promise.all(
        [...assets].map((url) =>
          fetch(url)
            .then((res) => (res.ok ? cache.put(url, res) : null))
            .catch(() => null),
        ),
      );
    }
  } catch {
    // online deyilsə shell kifayətdir
  }
  await Promise.all(
    API_FILES.map((name) => {
      const url = `${SCOPE}api/${name}`;
      return fetch(url)
        .then((res) => {
          const type = res.headers.get("content-type") || "";
          if (res.ok && type.includes("json")) return cache.put(url, res);
          return null;
        })
        .catch(() => null);
    }),
  );
}

self.addEventListener("install", (event) => {
  event.waitUntil(precache().then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(keys.filter((key) => key !== VERSION).map((key) => caches.delete(key))),
      )
      .then(() => self.clients.claim()),
  );
});

async function networkFirst(request) {
  const cache = await caches.open(VERSION);
  try {
    const response = await fetch(request, { cache: "no-store" });
    if (response && response.ok) cache.put(request, response.clone());
    return response;
  } catch {
    const cached = await cache.match(request);
    return cached || Response.error();
  }
}

async function staleWhileRevalidate(request) {
  const cache = await caches.open(VERSION);
  const cached = await cache.match(request);
  const network = fetch(request)
    .then((response) => {
      if (response && response.ok) cache.put(request, response.clone());
      return response;
    })
    .catch(() => null);
  return cached || (await network) || Response.error();
}

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request, { cache: "no-store" })
        .then((response) => {
          if (response && response.ok) {
            caches.open(VERSION).then((cache) => cache.put(`${SCOPE}index.html`, response.clone()));
          }
          return response;
        })
        .catch(async () => {
          const cache = await caches.open(VERSION);
          return (
            (await cache.match(`${SCOPE}index.html`)) ||
            (await cache.match(SCOPE)) ||
            Response.error()
          );
        }),
    );
    return;
  }

  const path = url.pathname;
  if (path.includes("/api/")) {
    if (path.endsWith(".json")) {
      event.respondWith(networkFirst(request));
    }
    return;
  }

  if (
    path.startsWith(`${SCOPE}assets/`) ||
    /\.(css|js|png|svg|ico|woff2?|webmanifest)$/.test(path)
  ) {
    event.respondWith(staleWhileRevalidate(request));
  }
});
