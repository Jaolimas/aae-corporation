"""Provedores de IA atrás de uma interface única. Cada conversa guarda as mensagens no formato do provedor."""
import json
import os
from dataclasses import dataclass, field

import httpx

from ..config import get_settings


@dataclass
class ToolCall:
    id: str
    name: str
    args: dict


@dataclass
class Step:
    text: str = ""
    calls: list[ToolCall] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    model: str = ""
    cost_usd: float | None = None  # informado pelo provedor; nulo = calcular pela tabela de preços


class ProviderError(Exception):
    """Falha do provedor. O NEXUS tenta o próximo modelo da rota. `step` traz os tokens já cobrados."""

    def __init__(self, message: str, step: "Step | None" = None):
        super().__init__(message)
        self.step = step


def configured(kind: str) -> bool:
    s = get_settings()
    if s.aae_desktop or kind == "claude_code":
        from . import claude_code
        return s.aae_desktop and kind == "claude_code" and claude_code.status()["connected"]
    return bool({"anthropic": s.anthropic_api_key, "openai_compat": s.openai_compat_base_url, "ollama": s.ollama_base_url}.get(kind))


def start(kind: str, model: str, **kw) -> "Conversation":
    if kind == "claude_code":
        from .claude_code import ClaudeCodeConversation
        return ClaudeCodeConversation(kind, model, **kw)
    return {"anthropic": AnthropicConversation, "openai_compat": ChatConversation, "ollama": ChatConversation}[kind](kind, model, **kw)


class Conversation:
    def __init__(self, kind, model, *, system, user, tools, schema, max_tokens, effort="medium"):
        self.kind, self.model, self.system, self.tools, self.schema = kind, model, system, tools, schema
        self.max_tokens, self.effort = max_tokens, effort
        self.messages: list = [{"role": "user", "content": user}]

    def step(self, results: list[tuple[str, str, bool]] | None = None) -> Step:
        raise NotImplementedError

    def close(self) -> None:
        """Encerra o que a conversa mantém aberto."""


class AnthropicConversation(Conversation):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        import anthropic
        self.client = anthropic.Anthropic(api_key=get_settings().anthropic_api_key, base_url="https://api.anthropic.com", timeout=900)

    def step(self, results=None) -> Step:
        import anthropic
        if results is not None:
            self.messages.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": i, "content": c, "is_error": e} for i, c, e in results]})
        kw = {}
        if "haiku" not in self.model:  # recusa por política: a API repete em modelo alternativo na mesma chamada
            kw = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
        out = Step(model=self.model)
        for _ in range(4):  # pause_turn: continua de onde parou
            try:
                with self.client.beta.messages.stream(
                    model=self.model, max_tokens=self.max_tokens, messages=self.messages,
                    system=[{"type": "text", "text": self.system, "cache_control": {"type": "ephemeral"}}],
                    tools=[{"name": t["name"], "description": t["description"], "input_schema": t["schema"]} for t in self.tools],
                    output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": self.schema}}, **kw) as s:
                    r = s.get_final_message()
            except anthropic.AuthenticationError as e:
                raise ProviderError("A chave da Anthropic foi recusada. Verifique ANTHROPIC_API_KEY.", out) from e
            except anthropic.RateLimitError as e:
                raise ProviderError("Limite de uso da Anthropic atingido.", out) from e
            except anthropic.APIStatusError as e:
                raise ProviderError(f"Anthropic respondeu {e.status_code}: {e.message}", out) from e
            except anthropic.APIConnectionError as e:
                raise ProviderError("Sem conexão com a Anthropic.", out) from e
            except json.JSONDecodeError as e:
                raise ProviderError("Resposta fora do formato esperado.", out) from e
            u = r.usage
            out.input_tokens += u.input_tokens + (u.cache_read_input_tokens or 0) + (u.cache_creation_input_tokens or 0)
            out.output_tokens += u.output_tokens
            out.model = r.model
            # Blocos devolvidos sem alteração: a API valida o histórico.
            self.messages.append({"role": "assistant", "content": r.content})
            if r.stop_reason != "pause_turn":
                break
        if r.stop_reason == "tool_use":
            out.calls = [ToolCall(b.id, b.name, b.input) for b in r.content if b.type == "tool_use"]
        elif r.stop_reason == "end_turn":
            out.text = next((b.text for b in reversed(r.content) if b.type == "text"), "")
        else:
            raise ProviderError({"max_tokens": "A resposta foi cortada no limite de tokens.", "refusal": "O modelo recusou a solicitação.",
                                 "schema_enforcement_failed": "O modelo não produziu o formato exigido."}.get(r.stop_reason, f"Parada inesperada: {r.stop_reason}"), out)
        return out


class ChatConversation(Conversation):
    """API de chat compatível com OpenAI. Atende também o Ollama, em /v1."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        s = get_settings()
        self.messages.insert(0, {"role": "system", "content": self.system})
        base = s.ollama_base_url.rstrip("/") + "/v1" if self.kind == "ollama" else s.openai_compat_base_url.rstrip("/")
        self.url = base + "/chat/completions"
        self.headers = {"Authorization": f"Bearer {s.openai_compat_api_key}"} if self.kind != "ollama" and s.openai_compat_api_key else {}

    def _post(self, out: Step, **extra) -> dict:
        try:
            r = httpx.post(self.url, headers=self.headers, json={"model": self.model, "messages": self.messages, "max_tokens": self.max_tokens, **extra}, timeout=900)
            r.raise_for_status()
            d = r.json()
            c = d["choices"][0]
        except httpx.HTTPStatusError as e:
            raise ProviderError(f"{self.kind} respondeu {e.response.status_code}: {e.response.text[:200]}", out) from e
        except (httpx.HTTPError, ValueError, KeyError, IndexError) as e:
            raise ProviderError(f"Sem resposta válida de {self.kind}.", out) from e
        u = d.get("usage") or {}
        out.input_tokens += u.get("prompt_tokens", 0)
        out.output_tokens += u.get("completion_tokens", 0)
        if c.get("finish_reason") == "length":
            raise ProviderError("A resposta foi cortada no limite de tokens.", out)
        self.messages.append(c["message"])
        return c["message"]

    def step(self, results=None) -> Step:
        for i, c, _ in results or []:
            self.messages.append({"role": "tool", "tool_call_id": i, "content": c})
        out = Step(model=self.model)
        fmt = {"type": "json_schema", "json_schema": {"name": "resultado", "schema": self.schema, "strict": True}}
        if self.tools:
            m = self._post(out, tools=[{"type": "function", "function": {"name": t["name"], "description": t["description"], "parameters": t["schema"]}} for t in self.tools])
            if m.get("tool_calls"):
                for c in m["tool_calls"]:
                    try:
                        args = json.loads(c["function"]["arguments"] or "{}")
                    except json.JSONDecodeError:
                        args = {"_json_invalido": True}  # a validação da ferramenta devolve o erro ao modelo
                    out.calls.append(ToolCall(c["id"], c["function"]["name"], args))
                return out
            self.messages.append({"role": "user", "content": "Entregue agora o resultado final no formato JSON exigido."})
        out.text = self._post(out, response_format=fmt).get("content") or ""
        return out
