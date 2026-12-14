import { expect, test } from "@playwright/test";

async function resetState(request: import("@playwright/test").APIRequestContext, uid: string) {
  await request.post("/api/state", { data: { uid, field: "star", value: "0" } });
  await request.post("/api/state", { data: { uid, field: "status", value: "" } });
  await request.post("/api/state", { data: { uid, field: "read", value: "0" } });
}

test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await expect(page.locator(".brand b")).toHaveText("Şəxsi Köməkçi 2.0");
});

test("loads dashboard and all items", async ({ page }) => {
  await expect(page.getByText("Son 14 gün")).toBeVisible();
  await page.locator(".tab", { hasText: "Bütün elanlar" }).click();
  await expect(page.locator(".card").first()).toBeVisible();
});

test("dashboard shows opportunity source health", async ({ page }) => {
  await expect(page.getByText("Mənbə sağlamlığı")).toBeVisible();
  await expect(page.locator(".mini-stats")).toContainText("aktiv");
});

test("search filters items", async ({ page }) => {
  await page.locator(".tab", { hasText: "Bütün elanlar" }).click();
  const first = await page.locator(".card").first().innerText();
  const token = first.split(/\s+/)[0].slice(0, 4);
  await page.locator(".search").fill(token);
  await expect(page.locator(".card").first()).toBeVisible();
});

test("star and starred tab", async ({ page, request }) => {
  await page.locator(".tab", { hasText: "Bütün elanlar" }).click();
  const card = page.locator(".card").first();
  const uid = await card.getAttribute("data-uid");
  expect(uid).toBeTruthy();
  await card.locator(".star").click();
  await page.locator(".tab", { hasText: "Ulduzlar" }).click();
  await expect(page.locator(".card").first()).toBeVisible();
  if (uid) await resetState(request, uid);
});

test("status and history", async ({ page, request }) => {
  await page.locator(".tab", { hasText: "Bütün elanlar" }).click();
  const card = page.locator(".card").first();
  const uid = await card.getAttribute("data-uid");
  expect(uid).toBeTruthy();
  await Promise.all([
    page.waitForResponse(
      (res) =>
        res.url().includes("/api/state") &&
        res.request().method() === "POST" &&
        res.ok() &&
        (res.request().postData() || "").includes('"field":"status"'),
    ),
    card.locator(".status-btn").click(),
  ]);
  await expect(card.locator(".status-btn")).toHaveClass(/on/);
  await page.locator(".tab", { hasText: "Müraciət" }).click();
  await expect(page.locator(".card").first()).toBeVisible({ timeout: 8000 });
  await expect(page.getByText("Status tarixçəsi")).toBeVisible();
  if (uid) await resetState(request, uid);
});

test("command palette opens and navigates", async ({ page }) => {
  await page.keyboard.press("Control+k");
  await expect(page.locator(".palette-box")).toBeVisible();
  await page.locator(".palette-input").fill("Xaricdə iş");
  await page.locator(".palette-item").first().click();
  await expect(page.getByRole("heading", { name: "Xaricdə işlər" })).toBeVisible();
});

test("opportunity detail modal opens", async ({ page }) => {
  await page.locator(".tab", { hasText: "Xaricdə iş" }).click();
  await page.locator(".card .secondary").first().click();
  await expect(page.locator(".modal")).toBeVisible();
  await expect(page.locator(".detail-grid")).toContainText("Viza");
  await page.locator(".modal-close").click();
  await expect(page.locator(".modal")).toHaveCount(0);
});

test("opportunity search and filters work", async ({ page }) => {
  await page.locator(".tab", { hasText: "Xaricdə iş" }).click();
  const title = await page.locator(".card.opportunity-card h3 a").first().innerText();
  const token = title
    .split(/[^\p{L}\p{N}]+/u)
    .filter((x) => x.length > 3)
    .sort((a, b) => b.length - a.length)[0]
    .slice(0, 5);
  await page.locator(".opp-search").fill(token);
  await expect(page.locator(".card.opportunity-card").first()).toBeVisible();

  await page.locator(".filters .toggle", { hasText: "Yalnız təsdiqli" }).locator("input").check();
  await expect(page.locator(".card.opportunity-card").first()).toBeVisible();

  await page.locator(".filters .toggle", { hasText: "7 gündə bitən" }).locator("input").check();
  const kinds = await page
    .locator(".card.opportunity-card")
    .evaluateAll((nodes) => nodes.map((n) => n.getAttribute("data-deadline")));
  for (const kind of kinds) expect(["today", "soon"]).toContain(kind);

  await page.locator(".filters .reset").click();
  await expect(page.locator(".opp-search")).toHaveValue("");
  await expect(page.locator(".card.opportunity-card").first()).toBeVisible();
});

test("education cards expose verified deadline info", async ({ page }) => {
  await page.locator(".tab", { hasText: "Xaricdə təhsil" }).click();
  await page.locator(".opp-search").fill("Eiffel");
  const card = page.locator(".card.opportunity-card").first();
  await expect(card).toBeVisible();
  await card.locator(".secondary", { hasText: "Ətraflı" }).click();
  const modal = page.locator(".modal");
  await expect(modal).toContainText("2027-01-06");
  await expect(modal).toContainText("Tarix qeydi");
  await expect(modal.locator("a", { hasText: "Rəsmi tarixlər" })).toBeVisible();
  await page.locator(".modal-close").click();

  await page.locator(".opp-search").fill("DAAD");
  await expect(page.locator(".card.opportunity-card .deadline-check").first()).toBeVisible();
});

test("theme toggle persists class", async ({ page }) => {
  const button = page.locator('button[title*="rejim"]').first();
  await button.click();
  await expect(page.locator("body")).toHaveClass(/light/);
  await button.click();
  await expect(page.locator("body")).not.toHaveClass(/light/);
});

test("compact density persists and slash focuses search", async ({ page }) => {
  const density = page.getByRole("button", { name: "Sıx rejim" });
  await density.click();
  await expect(page.locator("body")).toHaveClass(/compact/);
  await page.reload();
  await expect(page.locator("body")).toHaveClass(/compact/);
  await page.getByRole("button", { name: "Geniş rejim" }).click();
  await expect(page.locator("body")).not.toHaveClass(/compact/);

  await page.locator("body").click({ position: { x: 5, y: 5 } });
  await page.keyboard.press("/");
  await expect(page.locator(".search")).toBeFocused();
});

test("print header is hidden on screen", async ({ page }) => {
  await expect(page.locator(".print-head")).toBeHidden();
  await expect(page.locator(".print-head")).toContainText("Şəxsi Köməkçi 2.0");
});

test("360px viewport has no horizontal overflow", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto("/");
  await page.locator(".tab", { hasText: "Xaricdə təhsil" }).click();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow).toBeLessThanOrEqual(2);
});

test("mobile layout has no horizontal overflow", async ({ page }) => {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow).toBeLessThanOrEqual(2);
});
