export const date = (s?: string | null) => (s ? new Date(s.length === 10 ? s + "T12:00" : s).toLocaleDateString("pt-BR", { day: "2-digit", month: "short", year: "numeric" }) : "");
export const time = (s?: string | null) => (s ? new Date(s).toLocaleString("pt-BR", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }) : "");
export const usd = (n: number) => n.toLocaleString("pt-BR", { style: "currency", currency: "USD", minimumFractionDigits: 2, maximumFractionDigits: n > 0 && n < 0.1 ? 4 : 2 });
export const brl = (n: number) => n.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
export const num = (n: number, d = 2) => n.toLocaleString("pt-BR", { maximumFractionDigits: d, minimumFractionDigits: d });
export const bytes = (n: number) => (n > 1e6 ? `${num(n / 1e6, 1)} MB` : `${num(Math.max(n / 1e3, 0.1), 1)} kB`);
export const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;

type Tone = "ok" | "accent" | "warn" | "danger" | "muted";
export const TASK: Record<string, [string, Tone]> = {
  queued: ["Na fila", "muted"], assigned: ["Atribuída", "accent"], running: ["Em execução", "accent"], waiting_for_input: ["Aguarda informação", "warn"], waiting_for_approval: ["Aguarda aprovação", "warn"],
  approved: ["Aprovada", "ok"], rejected: ["Rejeitada", "danger"], blocked: ["Bloqueada", "warn"], failed: ["Falhou", "danger"], completed: ["Concluída", "ok"], cancelled: ["Cancelada", "muted"],
};
export const DOC: Record<string, [string, Tone]> = { draft: ["Rascunho", "muted"], in_review: ["Em análise", "warn"], approved: ["Aprovado", "ok"], rejected: ["Rejeitado", "danger"], superseded: ["Substituído", "muted"], pending: ["Pendente", "warn"] };
export const EXP: Record<string, [string, Tone]> = { ready: ["Pronta", "ok"], failed: ["Reprovada nos testes", "danger"], published: ["Publicada", "ok"], retired: ["Substituída", "muted"] };
export const PROJECT: Record<string, [string, Tone]> = { active: ["Ativo", "accent"], on_hold: ["Em espera", "warn"], completed: ["Concluído", "muted"], cancelled: ["Cancelado", "muted"] };
export const LIVE: Record<string, [string, Tone]> = { working: ["Trabalhando", "accent"], attention: ["Precisa de você", "warn"], queued: ["Com tarefa na fila", "muted"], idle: ["Disponível", "muted"], paused: ["Pausado", "danger"] };

const ACTIONS: Record<string, string> = {
  "auth.login": "entrou no sistema", "auth.failed": "Tentativa de acesso recusada", "auth.account_changed": "passou o estúdio para outra conta Claude", "auth.setup": "criou o administrador", "auth.password_changed": "trocou a senha", "user.created": "criou um usuário", "user.updated": "editou um usuário",
  "client.created": "cadastrou um cliente", "client.updated": "editou um cliente", "project.created": "criou o projeto", "project.updated": "editou o projeto", "project.briefing": "atualizou o briefing", "project.member_added": "incluiu uma pessoa na equipe",
  "project.member_removed": "retirou uma pessoa da equipe", "asset.uploaded": "enviou um arquivo", "asset.downloaded": "baixou um arquivo", "document.created": "criou um documento", "approval.requested": "pediu aprovação", "approval.approved": "aprovou",
  "approval.rejected": "rejeitou", "workflow.started": "iniciou um workflow", "workflow.completed": "Workflow concluído", "workflow.cancelled": "Workflow encerrado", "task.delivered": "entregou uma tarefa", "task.answered": "respondeu a uma tarefa",
  "task.retried": "repetiu uma tarefa", "task.cancelled": "cancelou uma tarefa", "tool.used": "usou uma ferramenta", "tool.denied": "teve uma ferramenta negada", "experience.built": "gerou uma experiência", "request.routed": "fez um pedido ao NEXUS",
  "memory.added": "registrou na memória", "memory.corrected": "corrigiu a memória", "schedule.updated": "atualizou o cronograma", "budget.updated": "atualizou o orçamento", "settings.limits": "alterou os limites de IA", "settings.provider": "alterou um provedor",
  "settings.provider_tested": "testou um provedor", "settings.model_added": "cadastrou um modelo", "settings.model_updated": "editou um modelo", "backup.created": "gerou um backup", "agent.paused": "pausou um agente", "agent.active": "reativou um agente",
  "memory.operational_added": "registrou memória operacional", "memory.operational_archived": "arquivou memória operacional",
};
export const actionText = (a: string) => ACTIONS[a] ?? a;
