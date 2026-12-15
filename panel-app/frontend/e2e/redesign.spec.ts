import { expect, test } from "@playwright/test";

test.describe("redesign interactions", () => {
  test("item drawer opens and Escape closes it", async ({ page, isMobile }) => {
    test.skip(Boolean(isMobile), "desktop interaction check");
    await page.goto("/#/all");
    await expect(page.locator(".card.item-card h3 a").first()).toBeVisible();
    await page.locator(".card.item-card h3 a").first().click();
    await expect(page.locator(".drawer-panel")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.locator(".drawer-panel")).toHaveCount(0);
  });

  test("listing view mode switches and persists after reload", async ({ page, isMobile }) => {
    test.skip(Boolean(isMobile), "desktop interaction check");
    await page.goto("/#/all");
    await expect(page.locator(".card.item-card").first()).toBeVisible();
    await page.locator('.view-btn[title="Cədvəl görünüşü"]').click();
    await expect(page.locator(".table-view")).toBeVisible();
    await page.reload();
    await expect(page.locator(".table-view")).toBeVisible();
  });

  test("question mark opens keyboard shortcuts dialog", async ({ page, isMobile }) => {
    test.skip(Boolean(isMobile), "desktop interaction check");
    await page.goto("/");
    await page.locator("body").click({ position: { x: 5, y: 5 } });
    await page.keyboard.press("Shift+?");
    await expect(page.locator(".shortcut-list")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.locator(".shortcut-list")).toHaveCount(0);
  });

  test("accent color changes from settings", async ({ page, isMobile }) => {
    test.skip(Boolean(isMobile), "desktop interaction check");
    await page.goto("/#/settings");
    await page.locator('.accent-swatch[aria-label="Okean"]').click();
    await expect(page.locator("body")).toHaveAttribute("data-accent", "ocean");
  });
});
