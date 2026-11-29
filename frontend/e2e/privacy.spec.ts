import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";
import { fixture, scan } from "./helpers";

// FR-12 / privacy statement: the submitted source never comes back in any response, report or
// browser storage. A unique comment marker makes any leak detectable.
test("submitted source never appears in responses, reports or browser storage", async ({ page }) => {
  const marker = `PRIVACY_MARKER_${Date.now()}`;
  const source = fixture("locked_ether.sol").replace("pragma", `// ${marker}\npragma`);
  const bodies: string[] = [];
  page.on("response", async (r) => {
    if (r.url().includes("/ui/")) return;
    try {
      bodies.push(await r.text());
    } catch {
      /* downloads have no readable body here */
    }
  });
  await scan(page, "Private.sol", source);
  await expect(page.getByTestId("verdict")).toContainText("High");
  for (const name of ["Download PDF", "Download Markdown", "Download JSON"]) {
    const [d] = await Promise.all([page.waitForEvent("download"), page.getByRole("link", { name }).click()]);
    expect(readFileSync((await d.path())!).includes(marker), name).toBe(false);
  }
  await page.reload();
  await expect(page.getByTestId("verdict")).toBeVisible();
  expect(bodies.length).toBeGreaterThan(1);
  for (const b of bodies) expect(b.includes(marker)).toBe(false);
  const stored = await page.evaluate(() => JSON.stringify({ ...localStorage }) + JSON.stringify({ ...sessionStorage }) + document.cookie);
  expect(stored.includes(marker)).toBe(false);
  expect(stored).toBe("{}{}");
});
