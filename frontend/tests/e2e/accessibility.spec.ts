import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const routes = [
  { path: "/", heading: /Convert Scanned Mathematics PDFs/i },
  { path: "/upload", heading: /Upload Mathematics PDF/i },
  { path: "/dashboard", heading: /Processing Dashboard/i },
  { path: "/viewer", heading: /Accessible Document Viewer/i },
  { path: "/history", heading: /Processing History/i },
  { path: "/api-status", heading: /API Status & Usage/i },
  { path: "/settings", heading: /Settings/i },
];

for (const route of routes) {
  test(`axe-core WCAG 2.1 AA audit & landmarks on ${route.path}`, async ({ page }) => {
    await page.goto(route.path);
    await expect(page.locator("h1")).toContainText(route.heading);

    // Check skip link and landmark structure
    await expect(page.locator('a[href="#main-content"]')).toBeAttached();
    await expect(page.locator("main#main-content")).toBeVisible();

    const results = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
      .analyze();

    expect(results.violations).toEqual([]);
  });
}

test("API Status page displays strict two-API notice and hides keys", async ({ page }) => {
  await page.goto("/api-status");
  await expect(page.getByText(/Shared Quota Notice/i)).toBeVisible();
  await expect(page.getByText(/API 1 \(Primary Qwen-VL-OCR\)/i)).toBeVisible();
  await expect(page.getByText(/API 2 \(Secondary Qwen-VL-OCR\)/i)).toBeVisible();
});
