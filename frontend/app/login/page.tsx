"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { Glass } from "@/components/glass";
import { Mark } from "@/components/shell";
import { Failure, Text } from "@/components/ui";
import { api, ApiError, useApi } from "@/lib/api";

const enter = (me: { role_id: string }) => {
  const next = new URLSearchParams(location.search).get("next"), to = next && new URL(next, location.origin);
  location.href = to && to.origin === location.origin && !to.pathname.startsWith("/login") ? to.href : me.role_id === "client" ? "/projects" : "/";
};

type Local = { installed: boolean; connected: boolean; email: string | null; plan: string | null; link: string | null };
/** Programa instalado: a entrada acontece no próprio Claude Code. Aqui só se espera o resultado. */
function LocalEntry() {
  const [key, setKey] = useState<string | null>(), [st, setSt] = useState<Local>(), [error, setError] = useState<ApiError>(), [busy, setBusy] = useState(false), [waiting, setWaiting] = useState(false), auto = useRef(false);
  useEffect(() => {
    const k = new URLSearchParams(location.hash.slice(1)).get("k");
    if (k) { auto.current = true; sessionStorage.setItem("aae-k", k); history.replaceState(null, "", location.pathname + location.search); }
    setKey(k ?? sessionStorage.getItem("aae-k"));
  }, []);
  const check = useCallback(() => (key ? api<Local>("/auth/local/status", { body: { key } }).then((s) => { setSt(s); if (s.connected) setWaiting(false); setError(undefined); }).catch(setError) : undefined), [key]);
  useEffect(() => { check(); }, [check]);
  useEffect(() => { if (!st || st.connected) return; const t = setInterval(check, 3000); return () => clearInterval(t); }, [st, check]);
  const go = async (path: string, extra = {}) => { setBusy(true); setError(undefined); try { return await api(path, { body: { key, ...extra } }); } catch (x) { setError(x as ApiError); } finally { setBusy(false); } };
  const open = (adopt = false) => go("/auth/local", { adopt }).then((me) => me && enter(me));
  // Aberto pelo ícone ou recém-conectado: entra sozinho. Depois de "Sair", espera o clique
  useEffect(() => { if (st?.connected && auto.current) { auto.current = false; open(); } });
  if (key === undefined || (key && !st && !error)) return <p className="text-muted" role="status">Conferindo o Claude Code…</p>;
  if (error?.status === 0) return <Failure error={error} />;
  if (!key || (error?.status === 403 && !st)) return <p>Abra o AAE Corporation pelo ícone do programa, na área de trabalho ou no menu Iniciar.</p>;
  const big = "btn btn-main min-h-12 w-full text-[1rem]";
  return <div className="space-y-5">
    {!st ? null : !st.installed ? <><p>Os agentes trabalham com o Claude Code, que ainda não está neste computador. Instale pela página oficial e volte aqui: esta tela percebe sozinha.</p><a className={big} href="https://claude.com/claude-code" target="_blank" rel="noreferrer">Abrir a página do Claude Code</a></>
      : !st.connected ? <><p>Entre com a sua conta no Claude Code. A página abre no navegador, sem chave de API. O AAE Corporation não vê a sua senha.</p><button type="button" className={big} disabled={busy} onClick={() => go("/auth/local/connect").then((r) => { if (r) { auto.current = true; setWaiting(true); } })}>{waiting ? "Abrir de novo" : "Conectar o Claude Code"}</button>{waiting && <p role="status" className="text-sm text-muted">Esperando você concluir a entrada no navegador…{st.link && <> <a className="underline" href={st.link} target="_blank" rel="noreferrer">Abrir a página</a></>}</p>}</>
      : error?.status === 409 ? <><p>Este estúdio foi criado com outra conta. Entre com ela no Claude Code ou passe o estúdio, com todos os projetos, para <strong className="break-all">{st.email}</strong>.</p><button type="button" className={big} disabled={busy} onClick={() => open(true)}>Passar para esta conta</button></>
      : <><p>Claude Code conectado{st.email && <> como<strong className="block break-words">{st.email}</strong></>}</p><button type="button" className={big} disabled={busy} onClick={() => open()}>{busy ? "Aguarde" : "Entrar com esta conta"}</button></>}
    {error?.status !== 409 && <Failure error={error} />}
  </div>;
}

export default function Login() {
  const { data: st, error: down } = useApi<{ setup_required: boolean; token_required: boolean; desktop?: boolean }>("/auth/status");
  const [error, setError] = useState<ApiError>(), [busy, setBusy] = useState(false), setup = st?.setup_required;
  async function send(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true); setError(undefined);
    try {
      const me = await api(setup ? "/auth/setup" : "/auth/login", { body: Object.fromEntries(new FormData(e.currentTarget)) });
      enter(me);
    } catch (x) { setError(x as ApiError); setBusy(false); }
  }
  return (
    <main className="relative grid min-h-dvh place-items-center overflow-hidden p-4">
      <picture aria-hidden><source media="(prefers-color-scheme: dark)" srcSet="/capa-noite.webp" /><img src="/capa-dia.webp" alt="" className="absolute inset-0 size-full object-cover" /></picture>
      <Glass className="w-full max-w-md rounded-3xl p-7 sm:p-10">
        <Mark />
        <h1 className="mb-7 mt-8 text-3xl sm:text-4xl">{setup ? "Crie o primeiro acesso" : "Entre no estúdio"}</h1>
        {down && !st && <Failure error={down} />}
        {st?.desktop ? <LocalEntry /> : st && <form onSubmit={send} className="space-y-5">
          {setup && <><p>Este acesso será o administrador: cadastra a equipe, os perfis e os provedores de IA.</p><Text label="Nome" name="name" required minLength={2} autoComplete="name" /></>}
          <Text label="E-mail" name="email" type="email" required autoComplete="username" />
          <Text label="Senha" name="password" type="password" required minLength={setup ? 12 : undefined} autoComplete={setup ? "new-password" : "current-password"} hint={setup ? "Ao menos 12 caracteres." : undefined} />
          {st.token_required && <Text label="Código de instalação" name="token" required hint="Está em AAE_SETUP_TOKEN, no servidor." />}
          <Failure error={error} />
          <button className="btn btn-main min-h-12 w-full text-[1rem]" disabled={busy}>{busy ? "Aguarde" : setup ? "Criar acesso" : "Entrar"}</button>
        </form>}
        <p className="mt-7 text-sm">{st?.desktop ? "Seus projetos ficam neste computador. O que os agentes leem para trabalhar vai para a Anthropic pela sua conta." : "Acesso restrito à equipe e aos clientes convidados."}</p>
      </Glass>
    </main>
  );
}
