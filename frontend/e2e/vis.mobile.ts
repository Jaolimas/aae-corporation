import { expect, noOverflow, openDemo, shot, test } from "./base";

test("experiência no celular: painéis, direcional e destinos", async ({ page }) => {
  await openDemo(page);
  await page.waitForTimeout(1200); await noOverflow(page); await shot(page, "m-modelo");
  await page.getByRole("button", { name: "Passeio" }).click();
  await page.getByRole("button", { name: "Entrar pelo andar Térreo" }).click();
  const here = page.locator("p[aria-live=polite]"), stick = page.getByLabel("Controle de movimento");
  await page.getByRole("button", { name: "Ambientes", exact: true }).click(); await shot(page, "m-ambientes");
  await page.getByRole("button", { name: /^Cozinha/ }).click();
  await expect(here).toContainText("Cozinha");
  await page.waitForTimeout(500);
  const before = await page.locator("canvas[data-engine]").screenshot(), b = (await stick.boundingBox())!;
  await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2); await page.mouse.down(); await page.mouse.move(b.x + b.width / 2, b.y + 8, { steps: 4 }); await page.waitForTimeout(700); await page.mouse.up(); await page.waitForTimeout(300);
  expect((await page.locator("canvas[data-engine]").screenshot()).equals(before), "andou").toBe(false);
  await shot(page, "m-passeio");
  await page.getByRole("button", { name: "Estilo e luz" }).click();
  await page.getByRole("button", { name: "Contemporary Black" }).click(); await page.getByRole("button", { name: "Noite" }).click(); await page.waitForTimeout(700); await shot(page, "m-estilo");
  await page.getByRole("button", { name: "Planta" }).click(); await page.waitForTimeout(300);
  await noOverflow(page); await shot(page, "m-planta");
});

test("telas de gestão cabem no celular", async ({ page }) => {
  for (const [p, h] of [["/", ""], ["/projects", "Projetos"], ["/approvals", "Aprovações"], ["/agents", "Agentes"], ["/skills", "Skills"], ["/operations", "Operações"], ["/settings", "Configurações"], ["/visualization", "Visualização"]]) {
    await page.goto(p);
    await expect(page.getByRole("heading", { level: 1, ...(h ? { name: h } : {}) })).toBeVisible();
    await page.waitForTimeout(500); await noOverflow(page); await shot(page, `m${p.replaceAll("/", "-")}`, true);
  }
  await page.goto("/"); await page.getByRole("button", { name: "Menu" }).click();
  await page.getByRole("navigation", { name: "Principal" }).getByRole("link", { name: "Skills" }).click();
  await expect(page).toHaveURL(/skills/);
});
