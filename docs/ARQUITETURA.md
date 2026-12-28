# Arquitetura

```
Navegador ── Next.js (telas, Three.js) ── /api ──► FastAPI ──► PostgreSQL + pgvector
                                                      │              ▲
                                              eventos (WebSocket)    │ fila, estados, memória, auditoria
                                                      │              │
                                                   Worker ── NEXUS ──┘
                                                      │
                                    agente (LangGraph) ── provedor de IA
                                                      └── ferramentas ── arquivos (disco ou S3)
```

No programa instalado, `AAE Corporation.exe` liga o Python, que liga o banco, a API e o site neste computador. O provedor de IA é o Claude Code da pessoa.

## Partes

| Pasta | Papel |
|---|---|
| `agents/`, `skills/`, `orchestration/workflows/` | Fonte da verdade. Na partida, o banco é sincronizado a partir daqui |
| `backend/aae/nexus` | Orquestrador: roteamento, dependências, estados, retentativas, aprovações, memória e eventos |
| `backend/aae/ai` | Provedores, escolha de modelo por nível, alternativa em falha, limites e custo |
| `backend/aae/vis` | VIS-04: leitura de IFC ou JSON, geometria, GLB, plantas, sol e relatório de fidelidade |
| `backend/aae/security` | Sessões, senhas, perfis e isolamento por projeto |
| `backend/aae/api` | REST e WebSocket |
| `backend/aae/desktop.py`, `installer/`, `scripts/empacotar.py` | Programa instalado: partida, encerramento, restauração, instalador e montagem do pacote |
| `frontend/` | Oito telas e a experiência 3D |

## Como uma tarefa anda

1. Um workflow ou um pedido livre cria a tarefa. Em pedido livre, o NEXUS escolhe o agente comparando o texto com título, palavras-chave e skills.
2. O worker reserva a tarefa no PostgreSQL quando todas as dependências terminaram.
3. O agente recebe só o contexto do projeto, suas skills e suas ferramentas. O identificador do projeto vem do NEXUS, nunca do modelo.
4. O resultado precisa seguir o formato estruturado e responder a cada critério de aceitação. Se não seguir, volta para correção ou falha com motivo.
5. O documento nasce como rascunho. Só uma pessoa autorizada o torna definitivo.

## Decisões

| Decisão | Motivo |
|---|---|
| Fila no PostgreSQL, não no Redis | Uma fonte da verdade, com transação. Redis só acelera eventos e é opcional |
| LangGraph dentro da tarefa, NEXUS fora | O grafo conduz o raciocínio; o que precisa sobreviver a uma queda fica no banco |
| PostgreSQL embutido em desenvolvimento | Mesmo banco da produção, sem exigir Docker |
| Skills em arquivos | Revisão e versão como texto comum |
| Modelo desconhecido vira pendência | O VIS-04 não inventa medida: o relatório de fidelidade lista o que faltou |
| Modelos lidos em processo separado (`vis/isolated.py`) | Um arquivo que trava ou derruba o leitor não afeta o servidor. O processo não recebe chaves nem senha do banco |
| Claude Code chamado como programa, sem alteração (`ai/claude_code.py`) | Cada pessoa usa a própria conta e nenhuma credencial passa pelo sistema. Ele abre sem ferramentas próprias: os pedidos voltam em formato estruturado e o NEXUS executa com as permissões do agente |
| Provedor `claude_code` só no programa instalado | A conta de uma pessoa não pode atender outras em um servidor |
| Entrada por chave de abertura no programa instalado | A chave muda a cada abertura e passa da janela para a API. Outro site ou usuário do computador não entra |
| Banco embutido com senha no programa instalado | O PostgreSQL embutido nasce sem senha e atenderia qualquer usuário do Windows |
| Briefing, orçamento e cronograma só são gravados sobre a versão que a pessoa viu (`revision`) | Duas pessoas editando juntas não apagam o trabalho uma da outra sem saber |

## Segurança

- Sessão em cookie `HttpOnly`, `SameSite=Lax` e, em produção, `Secure`. Senhas com Argon2. Toda escrita exige cabeçalho próprio e origem autorizada.
- Projeto de outro cliente responde "não encontrado", para não revelar que existe.
- O endereço do terreno só aparece para perfis autorizados e nunca vai para um agente.
- Chaves ficam em variáveis de ambiente. O banco guarda só o nome da variável.
- Uploads são conferidos por conteúdo, não só por extensão.
- Nenhum agente tem permissão de aprovar, publicar, gastar ou apagar. Aprovação técnica exige CREA ou CAU cadastrado. O sistema não consulta o conselho.
