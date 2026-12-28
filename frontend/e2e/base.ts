import { test as base, expect, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

export const STATE = join(homedir(), ".aae", "e2e-session.json");
export const SHOTS = process.env.E2E_SHOTS;
export const env = Object.fromEntries(readFileSync(join(import.meta.dirname, "../../tests/e2e.env"), "utf8").split(/\r?\n/).filter((l) => /^\w+=/.test(l)).map((l) => [l.slice(0, l.indexOf("=")), l.slice(l.indexOf("=") + 1).trim()]));

/** Todo teste falha se a página registrar erro no console ou lançar exceção. */
export const test = base.extend<{ clean: void }>({
  storageState: STATE,
  clean: [async ({ page }, use) => {
    const errors: string[] = [];
    page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
    page.on("pageerror", (e) => errors.push(String(e)));
    await use();
    expect(errors, "erros no console").toEqual([]);
  }, { auto: true }],
});
export { expect };
export const shot = async (page: Page, name: string, full = false) => { if (SHOTS) await page.screenshot({ path: join(SHOTS, `${name}.png`), fullPage: full }); };
export const noOverflow = async (page: Page) => expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), "rolagem horizontal").toBeLessThanOrEqual(0);
export async function openDemo(page: Page) {
  await page.goto("/visualization");
  await page.locator("a[href^='/experience/']").first().click();
  await expect(page.locator("canvas[data-engine]")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("Montando a residência")).toBeHidden({ timeout: 30_000 });
}
