import { readFileSync } from "node:fs";
import { join } from "node:path";

// The official palette (owner directive 2026-11-30) and the contrast rules that keep it legible.
const css = readFileSync(join(process.cwd(), "src/styles.css"), "utf8").toLowerCase();

function lum(hex: string): number {
  const c = [0, 2, 4].map((i) => parseInt(hex.slice(1 + i, 3 + i), 16) / 255);
  const l = c.map((x) => (x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4));
  return 0.2126 * l[0] + 0.7152 * l[1] + 0.0722 * l[2];
}
const ratio = (a: string, b: string) => {
  const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p);
  return (x + 0.05) / (y + 0.05);
};

describe("official palette", () => {
  it("defines exactly the four brand colours", () => {
    for (const [name, hex] of [["black", "#000000"], ["violet", "#7d39eb"], ["lime", "#c6ff33"], ["white", "#ffffff"]])
      expect(css).toContain(`--${name}: ${hex};`);
  });
  it("uses the brand colours for page, ink and accent in both themes", () => {
    expect(css).toMatch(/--paper: var\(--white\)/);
    expect(css).toMatch(/--paper: var\(--black\)/);
    expect(css).toMatch(/--accent: var\(--violet\)/);
    expect(css).toMatch(/--accent: var\(--lime\)/);
  });
  it("only pairs colours that meet WCAG AA for text", () => {
    expect(ratio("#7d39eb", "#ffffff")).toBeGreaterThanOrEqual(4.5); // violet links and buttons on white
    expect(ratio("#c6ff33", "#000000")).toBeGreaterThanOrEqual(4.5); // lime accent on black, black text on lime
    expect(ratio("#b3261e", "#fbe4e2")).toBeGreaterThanOrEqual(4.5); // High chip, light
    expect(ratio("#8a5a00", "#f8ecd4")).toBeGreaterThanOrEqual(4.5); // Medium chip, light
    expect(ratio("#ff8f86", "#3a1513")).toBeGreaterThanOrEqual(4.5); // High chip, dark
    expect(ratio("#e6b85c", "#33270c")).toBeGreaterThanOrEqual(4.5); // Medium chip, dark
    expect(ratio("#5a5a5a", "#f4f4f4")).toBeGreaterThanOrEqual(4.5); // secondary text on surface, light
    expect(ratio("#a0a0a0", "#141414")).toBeGreaterThanOrEqual(4.5); // secondary text on surface, dark
  });
  it("never uses lime as text colour on the light theme", () => {
    const light = css.slice(css.indexOf(":root {"), css.indexOf("@media (prefers-color-scheme: dark)"));
    expect(light).not.toMatch(/--accent: var\(--lime\)/);
  });
});
