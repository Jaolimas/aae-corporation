# AAE Corporation: plano de implementação

## 1. Auditoria (26/12/2026)

| Item | Resultado |
|---|---|
| Repositório | Vazio. Nada a preservar, nenhuma aplicação paralela em risco |
| Disponível | Node 24, npm 11, Python 3.12, uv, git |
| Ausente | Docker, PostgreSQL, Redis, Ollama, chaves de IA, credenciais Autodesk |
| Pasta | Fica no OneDrive e tem espaço no caminho |

### Consequências
- **PostgreSQL sem Docker:** em desenvolvimento usamos `pgserver` (PostgreSQL 16 + pgvector embutidos). É o mesmo banco da produção, não SQLite.
- **Dados do banco e venv fora do OneDrive:** ficam em `~/.aae`. Sincronizar arquivos de banco abertos corrompe dados.
- **Redis é opcional:** a fila durável vive no PostgreSQL (`FOR UPDATE SKIP LOCKED`). Eventos usam Redis se `REDIS_URL` existir; senão, `LISTEN/NOTIFY`.
- **Sem provedor de IA, nada é simulado:** a tarefa vai para `blocked` com o motivo, e uma pessoa pode entregá-la manualmente. Etapas determinísticas (experiência 3D, interferências, quantitativos, insolação, cronograma) funcionam sem IA.

## 2. Inconsistências do brief e como foram resolvidas

| Inconsistência | Decisão |
|---|---|
| `bim-coordination` está no BIM-05, mas falta na lista 5.6 | Criada, pois o agente depende dela |
| O YAML de exemplo do VIS-04 omite `architectural-camera-controls` e `collision-and-navigation` | Vale a lista da seção 3 (12 skills) |
| `supplier-research` e `infrastructure-management` aparecem em dois departamentos | Um arquivo cada, compartilhado |
| `apps/` + `backend/` + `frontend/` + `orchestration/` se sobrepõem | Ver seção 3 |
| "Site de referência fornecido pelo usuário" | Nenhum endereço veio no brief. Pendente |

## 3. Estrutura adotada

| Pasta | Conteúdo | Equivale no brief a |
|---|---|---|
| `backend/aae/api` | API REST e WebSocket | `apps/api`, `backend/api` |
| `backend/aae/nexus` | Orquestrador, roteador, aprovações, memória, eventos | `orchestration/*` |
| `backend/aae/worker.py` | Executor de tarefas | `apps/worker`, `backend/workers` |
| `backend/aae/vis` | Pipeline do VIS-04 | — |
| `frontend/` | Next.js | `apps/web`, `frontend` |
| `orchestration/workflows` | Definições YAML dos 8 workflows | igual |
| `agents/`, `skills/` | Fonte da verdade; o banco é sincronizado a partir daqui | igual |

## 4. Decisões técnicas

1. **LangGraph** conduz a execução de um agente (preparar, pensar, agir, validar). O **NEXUS** cuida do que precisa ser durável: estados, dependências, retentativas e aprovações, em PostgreSQL.
2. **Agentes nunca aprovam.** A decisão só existe em rota autenticada por sessão humana. Aprovação técnica exige registro profissional (CREA/CAU) no usuário.
3. **Chaves de API só em variáveis de ambiente.** O banco guarda o nome da variável, nunca o valor.
4. **VIS-04 lê IFC ou `aae.residence/1` (JSON)** e gera GLB, `scene.json`, plantas SVG e relatório de fidelidade. Dado ausente vira pendência listada, nunca geometria inventada.
5. **Mobiliário na experiência é ambientação ilustrativa**, identificada assim e desligável.
6. **Isolamento por projeto:** toda rota passa por uma única verificação de acesso, e as ferramentas dos agentes recebem o projeto do NEXUS, não do modelo.

## 5. Fases

| Fase | Entrega | Verificação |
|---|---|---|
| 1 | Auditoria e plano | este arquivo |
| 2 | Banco, migrações, autenticação, API, armazenamento | `tests/test_security.py` |
| 3-4 | 47 agentes e 176 skills em arquivos | `tests/test_registry.py` |
| 5 | NEXUS, 8 workflows, memória, aprovações, modelos | `tests/test_nexus.py`, `tests/test_ai.py` |
| 6-7 | Telas de gestão, cronograma, orçamento, interferências | `frontend/e2e/app.spec.ts` |
| 8 | VIS-04 | `tests/test_vis.py`, `frontend/e2e/vis.*` |
| 9-10 | Testes completos, documentação, Docker, relatório | `docs/RELATORIO.md` |

## 6. Dependências externas

| Recurso | Falta | Impacto | Alternativa atual |
|---|---|---|---|
| Agentes com IA | chave de API ou Ollama | agentes não redigem entregáveis | entrega manual e ferramentas determinísticas |
| Revit / AutoCAD / APS | licença e credenciais | sem leitura de RVT/DWG | exportar IFC |
| Blender / Unreal | integração (o Blender 5.3 está instalado, sem ligação com o sistema) | sem renders offline | experiência WebGL |
| Docker | instalação | Compose não testado nesta máquina | execução local |
