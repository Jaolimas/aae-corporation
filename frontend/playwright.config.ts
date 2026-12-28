import { defineConfig, devices } from "@playwright/test";
import { homedir } from "node:os";
import { join } from "node:path";

export const python = process.env.AAE_PYTHON ?? join(homedir(), ".aae", "venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
// Sem reaproveitar servidores: se o sistema real estiver ligado, os testes param em vez de tocar nos dados dele.
const reuse = process.env.E2E_REUSE === "1";

export default defineConfig({
  testDir: "e2e", globalTeardown: reuse ? undefined : "./e2e/teardown.ts", outputDir: join(homedir(), ".aae", "e2e-results"), timeout: 60_000, expect: { timeout: 12_000 }, workers: 2, reporter: "list",
  use: { baseURL: "http://localhost:3000", channel: process.env.E2E_CHANNEL ?? "chrome", locale: "pt-BR", screenshot: "only-on-failure" },
  projects: [
    { name: "setup", testMatch: "login.setup.ts" },
    { name: "desktop", testMatch: "*.spec.ts", dependencies: ["setup"], use: { viewport: { width: 1440, height: 900 } } },
    { name: "mobile", testMatch: "*.mobile.ts", dependencies: ["setup"], use: { ...devices["Pixel 7"], channel: process.env.E2E_CHANNEL ?? "chrome" } },
  ],
  webServer: [
    { command: `"${python}" ../tests/e2e_server.py`, url: "http://127.0.0.1:8000/api/health", timeout: 120_000, reuseExistingServer: reuse },
    { command: "node node_modules/next/dist/bin/next start -p 3000", url: "http://localhost:3000/login", timeout: 60_000, reuseExistingServer: reuse },
  ],
});
