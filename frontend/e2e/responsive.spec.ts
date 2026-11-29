import { expect, test } from "@playwright/test";
import { fixture, scan } from "./helpers";

test("the result fits a phone screen without sideways scrolling", async ({ page }) => {
  await scan(page, "Locked.sol", fixture("locked_ether.sol"));
  for (const hash of ["", "#/benchmark", "#/recommendations", "#/about"]) {
    if (hash) await page.goto(`/ui/${hash}`);
    await page.waitForLoadState("networkidle");
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow, hash || "result").toBeLessThanOrEqual(0);
  }
});
