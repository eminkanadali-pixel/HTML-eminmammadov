import { existsSync } from "node:fs";
import { defineConfig, devices } from "@playwright/test";

const BASE_URL = process.env.E2E_BASE_URL || "http://127.0.0.1:5174";

function pythonBin() {
  if (process.env.E2E_PYTHON) return process.env.E2E_PYTHON;
  const win = "../backend/.venv/Scripts/python.exe";
  const posix = "../backend/.venv/bin/python";
  if (existsSync(win)) return win;
  if (existsSync(posix)) return posix;
  return "python";
}

export default defineConfig({
  testDir: "./e2e",
  timeout: 30000,
  fullyParallel: false,
  // desktop + mobile layihələri eyni test backend-ini (DB) paylaşır — paralel qaçışda yarış olmasın
  workers: 1,
  use: {
    baseURL: BASE_URL,
    trace: "retain-on-failure",
    channel: process.env.PLAYWRIGHT_CHANNEL || undefined,
  },
  webServer: process.env.E2E_BASE_URL
    ? undefined
    : [
        {
          command: `"${pythonBin()}" -X utf8 tests/e2e_server.py`,
          cwd: "../backend",
          url: "http://127.0.0.1:8790/api/health",
          reuseExistingServer: !process.env.CI,
          timeout: 60000,
        },
        {
          command: "npm run dev -- --port 5174",
          url: BASE_URL,
          reuseExistingServer: !process.env.CI,
          timeout: 60000,
          env: { VITE_API_TARGET: "http://127.0.0.1:8790", VITE_PORT: "5174" },
        },
      ],
  projects: [
    {
      name: "desktop",
      use: { ...devices["Desktop Chrome"] },
    },
    {
      name: "mobile",
      use: { ...devices["Pixel 7"] },
    },
  ],
});
