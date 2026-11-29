import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((f) => {
    const p = join(dir, f);
    return statSync(p).isDirectory() ? files(p) : [p];
  });
}

describe("source safety rules", () => {
  const src = files(join(__dirname, "../src")).map((p) => [p, readFileSync(p, "utf8")] as const);
  it("never injects raw HTML", () => {
    for (const [p, text] of src) expect(text, p).not.toMatch(/dangerouslySetInnerHTML|innerHTML|insertAdjacentHTML|eval\(/);
  });
  it("never stores data in browser storage", () => {
    for (const [p, text] of src) expect(text, p).not.toMatch(/localStorage|sessionStorage|indexedDB|document\.cookie/);
  });
  it("never claims tokens are checked for being locked (only ETH is)", () => {
    for (const [p, text] of src) expect(text, p).not.toMatch(/ETH or tokens could become/);
  });
  it("has no hard-coded benchmark numbers or sample findings", () => {
    for (const [p, text] of src) expect(text, p).not.toMatch(/FL-(MR|TL|WF|LD|ST)-\d{3}|recall\s*[:=]\s*0?\.\d/);
  });
});
