"""Imita o Claude Code nos testes: mesmo protocolo de linhas JSON, sem rede e sem conta."""
import json
import os
import sys

args = sys.argv[1:]
mode = os.environ.get("FAKE_CLAUDE", "ok")
if args[:2] == ["auth", "status"]:
    print(json.dumps({"loggedIn": mode != "off", "authMethod": "claude.ai", "email": os.environ.get("FAKE_CLAUDE_EMAIL", "Dona@example.com"), "subscriptionType": "pro"}))
    sys.exit()
opt = lambda k: args[args.index(k) + 1]
assert opt("--tools") == "" and opt("--setting-sources") == "" and "--strict-mcp-config" in args and "--no-session-persistence" in args and "--safe-mode" in args
assert not any(k.startswith("AAE_") for k in os.environ)
schema, system = json.loads(opt("--json-schema")), open(opt("--system-prompt-file"), encoding="utf-8").read()
sys.stdin.reconfigure(encoding="utf-8"); sys.stdout.reconfigure(encoding="utf-8")
total, criteria = 0.0, []
for n, line in enumerate(sys.stdin):
    if mode == "crash":
        sys.exit(1)
    total += 0.5
    if n == 0 and '"criterios_de_aceitacao"' in (text := json.loads(line)["message"]["content"]):
        criteria = json.loads(text[text.index("{"):])["tarefa"]["criterios_de_aceitacao"]
    out = {"type": "result", "is_error": False, "usage": {"input_tokens": 10, "cache_read_input_tokens": 90, "output_tokens": 20}, "total_cost_usd": total, "modelUsage": {"claude-teste": {"outputTokens": 20}}}
    if mode == "limit":
        out |= {"is_error": True, "result": "You've hit your session limit"}
    elif mode == "bad":
        out["structured_output"] = {"reply": {}}
    elif n == 0 and "`project_read`" in system:
        out["structured_output"] = {"reply": {"use_tools": [{"name": "project_read", "args": {}}]}}
    else:
        good = {"summary": "Estudo concluído ção", "deliverable": "Texto do entregável com conteúdo suficiente para passar na validação do sistema. " * 3, "assumptions": [], "open_points": [], "blocking_questions": [],
                "confidence": "alta", "sources": ["project_read"], "criteria_check": [{"criterion": c, "met": True, "evidence": "No texto"} for c in criteria]}
        out["structured_output"] = {"reply": {"result": good}}
    print(json.dumps({"type": "system"}), "não é JSON", json.dumps(out, ensure_ascii=False), sep="\n", flush=True)
