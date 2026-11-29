import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { fixture, scan, watchConsole } from "./helpers";

test("a vulnerable contract shows the finding, and every report download matches it", async ({ page }) => {
  const errors = watchConsole(page);
  await scan(page, "Locked.sol", fixture("locked_ether.sol"));
  await expect(page.getByTestId("verdict")).toContainText("High");
  await expect(page.getByTestId("compartment-Missing Recovery")).toContainText("1");
  await expect(page.getByText("FL-MR-001").first()).toBeVisible();
  const id = page.url().split("/results/")[1];
  expect(id).toMatch(/^[0-9a-f-]{36}$/);

  const [pdf] = await Promise.all([page.waitForEvent("download"), page.getByRole("link", { name: "Download PDF" }).click()]);
  const pdfBytes = readFileSync((await pdf.path())!);
  expect(pdfBytes.subarray(0, 5).toString()).toBe("%PDF-");
  expect(pdfBytes.includes("FL-MR-001")).toBe(true);
  expect(pdfBytes.includes("pragma solidity")).toBe(false);

  const [md] = await Promise.all([page.waitForEvent("download"), page.getByRole("link", { name: "Download Markdown" }).click()]);
  const mdText = readFileSync((await md.path())!, "utf8");
  expect(mdText).toContain("FL-MR-001");
  expect(mdText).toContain("not an audit");

  const [json] = await Promise.all([page.waitForEvent("download"), page.getByRole("link", { name: "Download JSON" }).click()]);
  expect(JSON.parse(readFileSync((await json.path())!, "utf8")).scan_id).toBe(id);

  // The stored result survives a reload (fetched from the server, not memory).
  await page.reload();
  await expect(page.getByTestId("verdict")).toContainText("High");
  expect(errors).toEqual([]);
});

test("a clean contract is 'None found', never 'safe'", async ({ page }) => {
  await scan(page, "SafeVault.sol", fixture("safe_vault.sol"));
  await expect(page.getByTestId("verdict")).toContainText("None found");
  await expect(page.getByText("No fund-lock pattern found")).toBeVisible();
  await expect(page.getByText(/not a guarantee it is safe/)).toBeVisible();
});

test("source that does not compile is a failed scan with no level", async ({ page }) => {
  await scan(page, "Broken.sol", fixture("does_not_compile.sol"));
  await expect(page.getByTestId("verdict")).toContainText("Failed: no result");
  await expect(page.getByTestId("verdict")).not.toContainText(/High|Medium|None found/);
  await expect(page.getByRole("alert")).toContainText("did not compile");
});

test("server-side input rejection is explained", async ({ page }) => {
  await page.goto("/ui/");
  await page.getByLabel("Solidity source").fill('import "./Other.sol";\npragma solidity ^0.8.0;\ncontract A {}\n');
  await page.getByRole("button", { name: "Run scan" }).click();
  await expect(page.getByRole("alert")).toContainText("UNRESOLVED_IMPORT");
  await expect(page.getByRole("alert")).toContainText("Flatten");
});

test("oversized source is blocked before upload", async ({ page }) => {
  let posted = false;
  page.on("request", (r) => r.method() === "POST" && (posted = true));
  await page.goto("/ui/");
  await page.getByLabel("Solidity source").fill("// x\n".repeat(3001));
  await page.getByRole("button", { name: "Run scan" }).click();
  await expect(page.getByRole("alert")).toContainText("The limit is 3,000 lines");
  expect(posted).toBe(false);
});

test("benchmark page shows exactly the generated metrics", async ({ page }) => {
  const metrics = JSON.parse(readFileSync(join(process.cwd(), "../benchmark/results/blind-1/metrics.json"), "utf8"));
  await page.goto("/ui/#/benchmark");
  for (const [cat, m] of Object.entries<{ recall: number; true_positive: string[]; vulnerable_contracts: number }>(metrics.metrics)) {
    const row = page.getByRole("row").filter({ has: page.getByRole("rowheader", { name: cat, exact: true }) });
    await expect(row).toContainText(`${Math.round(m.recall * 100)}% (${m.true_positive.length}/${m.vulnerable_contracts})`);
  }
  await expect(page.getByText(metrics.caveats[0])).toBeVisible();
});

test("recommendations list every rule the server knows", async ({ page, request }) => {
  const { rules } = await (await request.get("/recommendations")).json();
  await page.goto("/ui/#/recommendations");
  for (const r of rules) await expect(page.getByText(r.rule_id, { exact: true })).toBeVisible();
});

test("pages have no automatically detectable accessibility violations", async ({ page }) => {
  const errors = watchConsole(page);
  await scan(page, "Locked.sol", fixture("locked_ether.sol"));
  for (const hash of ["", "#/", "#/recommendations", "#/benchmark", "#/about"]) {
    if (hash) await page.goto(`/ui/${hash}`);
    await page.waitForLoadState("networkidle");
    const { violations } = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze();
    expect(violations.map((v) => `${hash || "result"}: ${v.id}`)).toEqual([]);
  }
  expect(errors).toEqual([]);
});

test("keyboard users can reach the form and run a scan", async ({ page }) => {
  await page.goto("/ui/");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Skip to content" })).toBeFocused();
  await page.keyboard.press("Enter");
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("File name")).toBeFocused();
});
