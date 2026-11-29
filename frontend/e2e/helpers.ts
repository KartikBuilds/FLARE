import { readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, type Page } from "@playwright/test";

export const fixture = (name: string) => readFileSync(join(process.cwd(), "../tests/fixtures", name), "utf8");

/** Fail the test on any console error, including CSP violations. */
export function watchConsole(page: Page): string[] {
  const errors: string[] = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(String(e)));
  return errors;
}

export async function scan(page: Page, name: string, source: string) {
  await page.goto("/ui/");
  await expect(page.getByText(/all required controls on/)).toBeVisible();
  await page.getByLabel("File name").fill(name);
  await page.getByLabel("Solidity source").fill(source);
  await page.getByRole("button", { name: "Run scan" }).click();
  await expect(page.getByTestId("verdict")).toBeVisible();
}
