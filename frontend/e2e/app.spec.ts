import { join } from "node:path";
import { expect, noOverflow, shot, test } from "./base";

const TEXT = "Entrega registrada pelo teste de interface, com texto suficiente para passar na validação de tamanho.";

test("todas as telas abrem com dados do servidor", async ({ page }) => {
  for (const [p, h] of [["/", ""], ["/projects", "Projetos"], ["/approvals", "Aprovações"], ["/agents", "Agentes"], ["/skills", "Skills"], ["/operations", "Operações"], ["/settings", "Configurações"], ["/visualization", "Visualização"]]) {
    await page.goto(p);
    await expect(page.getByRole("heading", { level: 1, ...(h ? { name: h } : {}) })).toBeVisible();
    await page.waitForTimeout(500); await noOverflow(page); await shot(page, `d${p.replaceAll("/", "-")}`, true);
  }
  await page.goto("/agents"); await expect(page.locator("a[href='/agents/VIS-04']").first()).toBeVisible(); expect(await page.locator("a[href^='/agents/']").evaluateAll((l) => new Set(l.map((a) => a.getAttribute("href"))).size)).toBe(47);
  await page.goto("/agents/VIS-04"); await expect(page.getByText("architectural-experience").first()).toBeAttached(); await expect(page.getByRole("heading", { level: 1 })).not.toHaveText("VIS-04"); await shot(page, "d-agente", true);
});

test("cliente, projeto, briefing, workflow, entrega manual e aprovação", async ({ page }) => {
  test.setTimeout(120_000);
  await page.goto("/projects?tab=clients");
  await page.getByRole("button", { name: "Novo cliente" }).click();
  await page.getByRole("dialog").getByLabel("Nome").fill("Cliente do Teste");
  await page.getByRole("button", { name: "Salvar cliente" }).click();
  await expect(page.getByRole("button", { name: /Cliente do Teste/ })).toBeVisible();
  await page.goto("/projects?new=1");
  await page.getByLabel("Nome do projeto").fill("Casa do Teste");
  await page.getByRole("dialog").getByLabel("Cliente").selectOption({ label: "Cliente do Teste" });
  await page.getByRole("button", { name: "Criar projeto" }).click();
  await expect(page).toHaveURL(/tab=briefing/);
  await page.getByLabel("Moradores").fill("Casal e dois filhos");
  await page.getByRole("button", { name: "Salvar briefing" }).click();
  await expect(page.getByText("Briefing salvo.")).toBeVisible();
  const url = page.url().split("?")[0];
  await page.goto(url);
  await page.getByRole("button", { name: "Iniciar" }).first().click();
  const rows = page.locator("a[href*='task=']");
  await expect(rows.first()).toBeVisible();
  await shot(page, "d-projeto", true);
  // Sem provedor de IA, a tarefa explica o motivo e aceita entrega de uma pessoa
  await rows.first().click();
  const panel = page.getByRole("dialog");
  await panel.getByRole("button", { name: "Entregar manualmente" }).click({ timeout: 25_000 });
  await panel.getByLabel("Resumo").fill("Resumo do teste");
  await panel.getByLabel("Entregável", { exact: true }).fill(TEXT);
  for (const c of await panel.getByRole("checkbox").all()) await c.check();
  await shot(page, "d-tarefa");
  await panel.getByRole("button", { name: "Registrar entrega" }).click();
  await expect(panel.getByText(TEXT)).toBeVisible();
  // Documento, pedido de aprovação e decisão
  await page.goto(`${url}?tab=documents`);
  await page.getByRole("button", { name: "Novo documento" }).click();
  await panel.getByLabel("Título").fill("Memorial do teste"); await panel.getByLabel("Conteúdo").fill(TEXT);
  await panel.getByRole("button", { name: "Salvar rascunho" }).click();
  await page.getByRole("button", { name: /Memorial do teste/ }).click();
  await panel.getByLabel("Tipo").selectOption("client_presentation"); await panel.getByLabel("Motivo").fill("Apresentar ao cliente");
  await panel.getByRole("button", { name: "Pedir aprovação" }).click();
  await page.goto("/approvals");
  await page.getByRole("button", { name: /Memorial do teste/ }).click();
  await shot(page, "d-aprovacao");
  await expect(panel.getByRole("button", { name: "Rejeitar" }).or(panel.locator(".note-warn"))).toBeVisible();
  if (await panel.getByRole("button", { name: "Aprovar" }).isVisible()) {
    await expect(panel.getByRole("button", { name: "Rejeitar" })).toBeDisabled();
    await panel.getByRole("button", { name: "Aprovar" }).click();
    await page.goto("/approvals?tab=decided"); await expect(page.getByRole("button", { name: /Memorial do teste/ })).toContainText("Aprovado");
  }
  for (const t of ["files", "schedule", "budget", "approvals", "memory", "history", "data", "experience"]) { await page.goto(`${url}?tab=${t}`); await page.waitForTimeout(400); await noOverflow(page); await shot(page, `d-projeto-${t}`, true); }
});

test("atualização em tempo real entre duas janelas", async ({ page, context }) => {
  const other = await context.newPage(), ws = page.waitForEvent("websocket", { timeout: 15_000 });
  await page.goto("/projects"); await ws;
  await page.getByRole("link", { name: /Residência Demonstração/ }).click();
  await expect(page.getByLabel("Peça ao NEXUS")).toBeVisible();
  await page.waitForTimeout(800);
  await other.goto(page.url());
  await other.getByLabel("Peça ao NEXUS").fill("Estudar a insolação do terreno para a sala principal");
  await other.getByRole("button", { name: "Enviar pedido" }).click();
  await expect(page.locator("a[href*='task=']").filter({ hasText: /insola/i }).first()).toBeVisible({ timeout: 8000 });
});

test("duas pessoas no mesmo orçamento: a segunda é avisada antes de gravar por cima", async ({ page, context }) => {
  await page.goto("/projects"); await page.getByRole("link", { name: /Residência Demonstração/ }).click(); await expect(page.getByLabel("Peça ao NEXUS")).toBeVisible();
  const url = `${page.url().split("?")[0]}?tab=budget`, other = await context.newPage(), item = (w: typeof page) => w.getByLabel("Item", { exact: true }).last(), dialog = other.getByRole("dialog");
  for (const w of [page, other]) { await w.goto(url); await w.getByRole("button", { name: "Editar itens" }).click(); await w.getByRole("button", { name: "Adicionar item" }).click(); await w.getByLabel("Categoria").last().fill("Teste"); }
  await item(page).fill("Item da primeira"); await item(other).fill("Item da segunda");
  await page.getByRole("button", { name: "Salvar orçamento" }).click(); await expect(page.getByText("Orçamento salvo.")).toBeVisible();
  // O aviso chega durante a edição, e o que foi digitado continua lá
  await expect(other.getByText(/Nova versão salva por você, em outra janela/)).toBeVisible({ timeout: 8000 }); await expect(item(other)).toHaveValue("Item da segunda");
  await other.getByRole("button", { name: "Salvar orçamento" }).click();
  await expect(dialog.getByText("Item da primeira")).toBeVisible(); await expect(dialog.getByText("Incluído")).toHaveCount(1); await other.waitForTimeout(600); await shot(other, "d-conflito");
  await dialog.getByRole("button", { name: "Voltar à minha edição" }).click(); await expect(item(other)).toHaveValue("Item da segunda");
  await page.reload(); await expect(page.getByRole("cell", { name: "Item da primeira" })).toBeVisible();
  await other.getByRole("button", { name: "Ver o que mudou" }).click(); await dialog.getByRole("button", { name: "Gravar a minha por cima" }).click();
  await expect(page.getByRole("cell", { name: "Item da segunda" })).toBeVisible({ timeout: 8000 }); await expect(page.getByRole("cell", { name: "Item da primeira" })).toHaveCount(0);
});

test("duas pessoas no mesmo briefing e no mesmo cronograma também são avisadas", async ({ page, context }) => {
  await page.goto("/projects"); await page.getByRole("link", { name: /Residência Demonstração/ }).click(); await expect(page.getByLabel("Peça ao NEXUS")).toBeVisible();
  const url = page.url().split("?")[0], other = await context.newPage(), dialog = other.getByRole("dialog"), notice = other.getByText(/Nova versão salva por você, em outra janela/), field = (w: typeof page) => w.getByLabel("Rotina");
  for (const w of [page, other]) { await w.goto(`${url}?tab=briefing`); await expect(field(w)).toBeVisible(); }
  // Quem não digitou nada só acompanha; quem digitou é avisado e não perde o texto
  await field(page).fill("Primeira rotina"); await page.getByRole("button", { name: "Salvar briefing" }).click(); await expect(page.getByText("Briefing salvo.")).toBeVisible();
  await expect(field(other)).toHaveValue("Primeira rotina", { timeout: 8000 }); await expect(notice).toHaveCount(0);
  await field(other).fill("Rotina da segunda"); await field(page).fill("Rotina da primeira"); await page.getByRole("button", { name: "Salvar briefing" }).click();
  await expect(notice).toBeVisible({ timeout: 8000 }); await expect(field(other)).toHaveValue("Rotina da segunda");
  await other.getByRole("button", { name: "Salvar briefing" }).click();
  await expect(dialog.getByText("Rotina: Rotina da primeira")).toBeVisible(); await other.waitForTimeout(600); await shot(other, "d-conflito-briefing");
  await dialog.getByRole("button", { name: "Gravar a minha por cima" }).click(); await expect(dialog).toBeHidden(); await expect(field(page)).toHaveValue("Rotina da segunda", { timeout: 8000 });
  await field(other).fill("Vou desistir"); await field(page).fill("Rotina final"); await page.getByRole("button", { name: "Salvar briefing" }).click();
  await other.getByRole("button", { name: "Ver o que mudou" }).click({ timeout: 8000 }); await dialog.getByRole("button", { name: /Descartar a minha/ }).click(); await expect(field(other)).toHaveValue("Rotina final");

  const act = (w: typeof page) => w.getByLabel("Atividade").last();
  for (const w of [page, other]) { await w.goto(`${url}?tab=schedule`); await w.getByRole("button", { name: "Editar atividades" }).click(); }
  await act(page).fill("Etapa da primeira"); await act(other).fill("Etapa da segunda");
  await page.getByRole("button", { name: "Salvar cronograma" }).click(); await expect(notice).toBeVisible({ timeout: 8000 });
  await other.getByRole("button", { name: "Salvar cronograma" }).click(); await expect(dialog.getByText(/Etapa da primeira/)).toBeVisible();
  await dialog.getByRole("button", { name: "Voltar à minha edição" }).click(); await expect(act(other)).toHaveValue("Etapa da segunda");
});

test("envio de arquivo recusa conteúdo falso e aceita o válido", async ({ page }) => {
  await page.goto("/projects"); await page.getByRole("link", { name: /Residência Demonstração/ }).click();
  await page.waitForURL(/projects\/.+/); await page.goto(`${page.url().split("?")[0]}?tab=files`);
  await page.getByLabel("Pasta").selectOption("documents");
  const form = page.request, base = page.url().split("?")[0].split("/").at(-1);
  const fake = await form.post(`/api/projects/${base}/assets`, { headers: { "x-aae": "1", origin: "http://localhost:3000" }, multipart: { folder: "documents", file: { name: "planta.pdf", mimeType: "application/pdf", buffer: Buffer.from("MZ isto não é um PDF") } } });
  expect([400, 415, 422]).toContain(fake.status());
  await page.getByLabel("Arquivo", { exact: true }).setInputFiles(join(import.meta.dirname, "../../IMPLEMENTATION_PLAN.md"));
  await page.getByRole("button", { name: "Enviar arquivo" }).click();
  await expect(page.getByRole("link", { name: "IMPLEMENTATION_PLAN.md" })).toBeVisible();
});

test("perfil de cliente vê só o que foi aprovado", async ({ page, browser }) => {
  const mail = `cliente${Date.now()}@teste.local`, pass = `c-${crypto.randomUUID()}`;
  await page.goto("/settings");
  await page.getByRole("button", { name: "Nova pessoa" }).click();
  const d = page.getByRole("dialog");
  await d.getByLabel("Nome").fill("Cliente Convidado"); await d.getByLabel("E-mail").fill(mail); await d.getByLabel("Perfil").selectOption("client"); await d.getByLabel("Senha inicial").fill(pass);
  await d.getByRole("button", { name: "Salvar pessoa" }).click(); await expect(page.getByText("Pessoa salva.")).toBeVisible();
  const ctx = await browser.newContext({ storageState: { cookies: [], origins: [] }, baseURL: "http://localhost:3000" }), c = await ctx.newPage();
  await c.goto("/login"); await c.getByLabel("E-mail").fill(mail); await c.getByLabel("Senha").fill(pass); await c.getByRole("button", { name: "Entrar" }).click();
  await expect(c).toHaveURL(/projects/);
  await expect(c.getByText("Você ainda não participa de nenhum projeto")).toBeVisible();
  await expect(c.getByRole("link", { name: "Agentes" })).toHaveCount(0);
  for (const p of ["agents/VIS-04", "skills", "dashboard", "operations", "audit", "settings", "users", "clients"]) expect((await c.request.get(`/api/${p}`)).status(), p).toBe(403);
  await shot(c, "d-cliente"); await ctx.close();
});
