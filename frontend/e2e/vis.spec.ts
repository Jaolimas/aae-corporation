import { expect, openDemo, shot, test } from "./base";

const STYLES = ["Modern Luxury", "Contemporary Black", "Organic Luxury", "Minimalist Premium", "Signature Residence"];

test("modelo 3D: seleção, cinco estilos, luz e cobertura", async ({ page }) => {
  await openDemo(page);
  const canvas = page.locator("canvas[data-engine]"), look = page.getByRole("complementary", { name: "Ambientação e controles" });
  await look.getByRole("button", { name: "Estilo e luz" }).click();
  await page.waitForTimeout(1500);
  await shot(page, "modelo-dia");
  const seen = new Set<string>();
  for (const s of STYLES) {
    await look.getByRole("button", { name: s }).click();
    await expect(look.getByRole("button", { name: s })).toHaveAttribute("aria-pressed", "true");
    await page.waitForTimeout(700);
    seen.add((await canvas.screenshot()).toString("base64"));
    await shot(page, `estilo-${s.toLowerCase().replaceAll(" ", "-")}`);
  }
  expect(seen.size).toBe(5);
  for (const t of ["Pôr do sol", "Noite"]) { await look.getByRole("button", { name: t }).click(); await page.waitForTimeout(700); await shot(page, `modelo-${t.toLowerCase().replaceAll(" ", "-")}`); }
  await look.getByRole("button", { name: "Dia", exact: true }).click();
  await look.getByRole("button", { name: "Controles" }).click();
  await look.getByRole("switch", { name: "Cobertura" }).click();
  await expect(look.getByRole("switch", { name: "Cobertura" })).toHaveAttribute("aria-checked", "false");
  await page.waitForTimeout(500); await shot(page, "modelo-sem-cobertura");
  await page.getByRole("button", { name: "De cima" }).click(); await page.waitForTimeout(1500); await shot(page, "modelo-de-cima");
  await page.getByRole("button", { name: /^Sala de estar/ }).click();
  await expect(look.getByRole("heading", { name: "Sala de estar" })).toBeVisible();
  for (const c of ["Lareira", /^Porta da varanda/, /^Cortina 1/, "Luz Sala de estar"]) {
    const sw = look.getByRole("switch", { name: c }), before = await sw.getAttribute("aria-checked");
    await sw.click();
    await expect(sw).toHaveAttribute("aria-checked", before === "true" ? "false" : "true");
  }
  await page.waitForTimeout(1500); await shot(page, "sala-controles");
  await expect(page.getByText("Não substitui documento executivo")).toBeVisible();
});

test("planta: seleção, medidas, pavimentos e zoom", async ({ page }) => {
  await openDemo(page);
  await page.getByRole("button", { name: "Planta" }).click();
  await page.getByRole("button", { name: /^Sala de estar/ }).click();
  await expect(page.getByText("6,83 m", { exact: true })).toBeVisible();
  await expect(page.getByText("5,83 m", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Aproximar" }).click();
  await page.getByRole("button", { name: "Tudo" }).click();
  await page.getByRole("button", { name: "Superior", exact: true }).click();
  await expect(page.locator("svg text", { hasText: "Suíte principal" })).toBeVisible();
  await expect(page.locator("svg text", { hasText: "Cozinha" })).toHaveCount(0);
  await shot(page, "planta-superior");
});

test("passeio: destinos, movimento, parede e porta", async ({ page }) => {
  await openDemo(page);
  await page.getByRole("button", { name: "Passeio" }).click();
  await page.getByRole("button", { name: "Entrar pelo andar Térreo" }).click();
  const here = page.locator("p[aria-live=polite]"), canvas = page.locator("canvas[data-engine]");
  await expect(here).toContainText("Sala de estar");
  for (const r of ["Cozinha", "Suíte principal", "Varanda", "Closet"]) { await page.getByRole("button", { name: new RegExp(`^${r}`) }).click(); await expect(here).toContainText(r); await page.waitForTimeout(500); await shot(page, `passeio-${r.toLowerCase().replaceAll(" ", "-")}`); }
  const a = await canvas.screenshot();
  await page.keyboard.down("KeyW"); await page.waitForTimeout(500); await page.keyboard.up("KeyW"); await page.waitForTimeout(300);
  expect((await canvas.screenshot()).equals(a), "andou").toBe(false);
  // Closet com a porta fechada: não há como sair, em nenhuma direção
  for (const k of ["KeyW", "KeyA", "KeyS", "KeyD"]) { await page.keyboard.down(k); await page.waitForTimeout(2200); await page.keyboard.up(k); await expect(here).toContainText("Closet"); }
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: "Passeio" })).toHaveAttribute("aria-pressed", "false");
});

test("escolha do andar: começa em cima, troca durante o passeio", async ({ page }) => {
  await openDemo(page);
  await page.getByRole("button", { name: "Passeio" }).click();
  await expect(page.getByRole("dialog").getByRole("button", { name: /^Entrar pelo andar/ })).toHaveCount(2);
  await page.getByRole("dialog").getByRole("button", { name: "Fechar" }).click();
  await expect(page.getByRole("button", { name: "Modelo 3D" })).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: "Passeio" }).click();
  await page.getByRole("button", { name: "Entrar pelo andar Superior" }).click();
  const here = page.locator("p[aria-live=polite]"), floor = page.getByRole("group", { name: "Andar do passeio" });
  await expect(here).toContainText("Galeria"); await expect(floor.getByRole("button", { name: "Superior" })).toHaveAttribute("aria-pressed", "true");
  await floor.getByRole("button", { name: "Térreo" }).click();
  await expect(here).toContainText("Sala de estar"); await expect(floor.getByRole("button", { name: "Térreo" })).toHaveAttribute("aria-pressed", "true");
});

test("materiais: ficha do ambiente e toque na superfície", async ({ page }) => {
  await openDemo(page);
  const look = page.getByRole("complementary", { name: "Ambientação e controles" });
  await expect(look.getByRole("button", { name: /^Fachada/ })).toBeVisible();
  await look.getByRole("button", { name: "Estilo e luz" }).click(); await look.getByRole("button", { name: "Modern Luxury" }).click(); await look.getByRole("button", { name: "Materiais" }).click();
  await page.getByRole("button", { name: /^Cozinha/ }).click();
  for (const x of [/^Piso.*Statuario/, /^Paredes.*Pintura mineral/, /^Teto.*Gesso liso/, /^Ilha.*Carrara/]) await expect(look.getByRole("button", { name: x })).toBeVisible();
  await look.getByRole("button", { name: /^Ilha/ }).click(); await expect(look.getByRole("definition").filter({ hasText: "Polido, chapa inteira" })).toBeVisible(); await expect(look.getByText("Onde aparece")).toBeVisible();
  await page.getByRole("button", { name: "Passeio" }).click(); await page.getByRole("button", { name: "Entrar pelo andar Térreo" }).click();
  await expect(page.getByText("Entrando na casa")).toBeHidden({ timeout: 30_000 }); await page.waitForTimeout(800);
  // No meio da tela, um pouco abaixo do horizonte, há sempre alguma superfície revestida
  await page.mouse.click(720, 700); await expect(page.getByRole("status").filter({ hasText: /Piso|Tapetes|Estofados|Bancadas|Tecidos|Marcenaria/ })).toBeVisible();
  await shot(page, "materiais-toque");
});
