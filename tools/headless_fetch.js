// Playwright əsaslı yüngül headless fetch.
// İstifadə: node tools/headless_fetch.js <url> [timeoutSeconds]
// Nəticə JSON olaraq stdout-a yazılır: {html, title, xhr:[{url,status,body}], error}
const { chromium } = require("playwright");

const url = process.argv[2];
const timeoutSec = Number(process.argv[3] || 25);
if (!url) {
  console.log(JSON.stringify({ html: "", title: "", xhr: [], error: "URL yoxdur" }));
  process.exit(0);
}

(async () => {
  const started = Date.now();
  let browser;
  const result = { html: "", title: "", xhr: [], error: "" };
  try {
    browser = await chromium.launch({ headless: true, args: ["--no-sandbox"] });
    const context = await browser.newContext({
      locale: "az-AZ",
      userAgent:
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 " +
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36 SexsiKomekciPanel/2.2",
      viewport: { width: 1366, height: 900 },
    });
    const page = await context.newPage();
    await page.route("**/*", (route) => {
      const type = route.request().resourceType();
      if (["image", "media", "font"].includes(type)) return route.abort();
      return route.continue();
    });
    const captured = [];
    page.on("response", async (response) => {
      try {
        const req = response.request();
        if (!["xhr", "fetch"].includes(req.resourceType())) return;
        const headers = response.headers();
        const ctype = String(headers["content-type"] || "");
        if (!/json|javascript|text\/plain/i.test(ctype)) return;
        if (captured.length >= 8) return;
        const body = await response.text();
        if (body.length > 300000) return;
        if (!/vacan|job|career|position|elan|qebul|admission|scholar|intern|title|name/i.test(body)) return;
        captured.push({
          url: response.url(),
          status: response.status(),
          method: req.method(),
          postData: req.postData() || "",
          contentType: ctype,
          body,
        });
      } catch (_err) {
        // cavab oxuna bilməyəndə susdurulur
      }
    });
    const navTimeout = Math.max(8000, timeoutSec * 1000 - 4000);
    await page.goto(url, { waitUntil: "domcontentloaded", timeout: navTimeout }).catch(() => null);
    await page.waitForLoadState("networkidle", { timeout: 6000 }).catch(() => null);
    await page.waitForTimeout(1200);
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight)).catch(() => null);
    await page.waitForTimeout(700);
    result.html = await page.content();
    result.title = await page.title();
    result.xhr = captured;
  } catch (err) {
    result.error = String(err && err.message ? err.message : err).slice(0, 200);
  } finally {
    if (browser) await browser.close().catch(() => null);
  }
  result.duration_ms = Date.now() - started;
  process.stdout.write(JSON.stringify(result));
})();
