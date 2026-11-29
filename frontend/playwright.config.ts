import { defineConfig, devices } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

// End-to-end tests run the real FLARE server (real compiler, real Slither, real sandbox) against the
// built interface. Nothing is mocked. PYTHON points at the interpreter that has FLARE installed.
const python = process.env.PYTHON ?? ".venv/bin/python";
const db = join(mkdtempSync(join(tmpdir(), "flare-e2e-")), "flare.db");

export default defineConfig({
  testDir: "./e2e",
  timeout: 180_000,
  expect: { timeout: 120_000 },
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [["list"]],
  use: { baseURL: "http://127.0.0.1:8765", trace: "retain-on-failure" },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] }, testIgnore: /responsive\.spec\.ts/ },
    { name: "mobile", use: { ...devices["Pixel 7"] }, testMatch: /responsive\.spec\.ts/ },
  ],
  webServer: {
    command: `${python} -m uvicorn --factory flare.api:create_app --host 127.0.0.1 --port 8765`,
    cwd: "..",
    url: "http://127.0.0.1:8765/health",
    reuseExistingServer: false,
    timeout: 60_000,
    env: { FLARE_DB_PATH: db, FLARE_ALLOW_COMPILER_DOWNLOAD: "0" },
  },
});
