import { expect, test } from "@playwright/test";
import { env, STATE } from "./base";

test("login recusa senha errada e aceita a certa", async ({ page }) => {
  await page.goto("/agents");
  await expect(page).toHaveURL(/\/login\?next=/);
  await page.getByLabel("E-mail").fill(env.E2E_EMAIL);
  await page.getByLabel("Senha").fill("senha-errada-123");
  await page.getByRole("button", { name: "Entrar" }).click();
  await expect(page.getByRole("alert").filter({ hasText: /\S/ })).toBeVisible();
  await page.getByLabel("Senha").fill(env.E2E_PASSWORD);
  await page.getByRole("button", { name: "Entrar" }).click();
  await expect(page).toHaveURL(/\/agents$/);
  await page.context().storageState({ path: STATE });
});
