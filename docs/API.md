# API

Base: `/api`. Em desenvolvimento, a referência interativa fica em http://localhost:8000/api/docs; em produção ela é desligada.

- **Acesso:** `POST /api/auth/login` cria o cookie de sessão.
- **Escrita:** todo POST, PUT, PATCH e DELETE exige o cabeçalho `x-aae: 1` e origem autorizada.
- **Erros:** `{"detail": "mensagem"}`. 401 sem sessão, 403 sem permissão, 404 inexistente ou de outro cliente, 409 conflito de estado, 422 dado inválido.
- **Tempo real:** WebSocket em `/api/ws`, com o mesmo cookie. Envia apenas eventos dos projetos que a pessoa pode ver.
- **Saúde:** `GET /api/health`, sem login.

## Acesso e pessoas

| Método | Endereço |
|---|---|
| GET | `/api/auth/status` |
| POST | `/api/auth/setup` |
| POST | `/api/auth/login` |
| POST | `/api/auth/local/status` (só no programa instalado, com a chave de abertura) |
| POST | `/api/auth/local/connect` (idem) |
| POST | `/api/auth/local` (idem) |
| POST | `/api/auth/logout` |
| GET | `/api/auth/me` |
| POST | `/api/auth/password` |
| GET | `/api/users` |
| GET | `/api/roles` |
| POST | `/api/users` |
| PATCH | `/api/users/{user_id}` |

## Projetos, tarefas e aprovações

| Método | Endereço |
|---|---|
| GET | `/api/clients` |
| POST | `/api/clients` |
| PUT | `/api/clients/{cid}` |
| GET | `/api/projects` |
| POST | `/api/projects` |
| GET | `/api/projects/{project_id}` |
| PATCH | `/api/projects/{project_id}` |
| GET | `/api/projects/{project_id}/briefing` |
| PUT | `/api/projects/{project_id}/briefing` |
| POST | `/api/projects/{project_id}/members` |
| DELETE | `/api/projects/{project_id}/members/{uid}` |
| GET | `/api/projects/{project_id}/versions` |
| GET | `/api/projects/{project_id}/audit` |
| GET | `/api/projects/{project_id}/assets` |
| POST | `/api/projects/{project_id}/assets` |
| GET | `/api/projects/{project_id}/assets/{aid}/download` |
| POST | `/api/projects/{project_id}/assets/{aid}/approval` |
| GET | `/api/projects/{project_id}/documents` |
| GET | `/api/projects/{project_id}/documents/{did}` |
| POST | `/api/projects/{project_id}/documents` |
| POST | `/api/projects/{project_id}/documents/{did}/approval` |
| GET | `/api/projects/{project_id}/memory` |
| POST | `/api/projects/{project_id}/memory` |
| PUT | `/api/projects/{project_id}/memory/{mid}` |
| GET | `/api/projects/{project_id}/schedule` |
| PUT | `/api/projects/{project_id}/schedule` |
| GET | `/api/projects/{project_id}/budget` |
| PUT | `/api/projects/{project_id}/budget` |
| POST | `/api/projects/{project_id}/requests` |
| POST | `/api/projects/{project_id}/workflows/{workflow_id}` |
| GET | `/api/tasks` |
| GET | `/api/tasks/{tid}` |
| POST | `/api/tasks/{tid}/answer` |
| POST | `/api/tasks/{tid}/submit` |
| POST | `/api/tasks/{tid}/retry` |
| POST | `/api/tasks/{tid}/cancel` |
| GET | `/api/approvals` |
| POST | `/api/approvals/{aid}/decision` |
| GET | `/api/experiences` |
| POST | `/api/projects/{project_id}/experiences` |
| GET | `/api/experiences/{eid}` |
| GET | `/api/experiences/{eid}/scene` |
| GET | `/api/experiences/{eid}/model.glb` |
| GET | `/api/experiences/{eid}/plans/{level}.svg` |
| POST | `/api/experiences/{eid}/publication` |

## Empresa, agentes, skills e configurações

| Método | Endereço |
|---|---|
| GET | `/api/company` |
| GET | `/api/dashboard` |
| POST | `/api/notifications/{nid}/resolve` |
| GET | `/api/agents/{agent_id}` |
| PATCH | `/api/agents/{agent_id}` |
| GET | `/api/skills` |
| GET | `/api/skills/{skill_id}` |
| GET | `/api/workflows` |
| GET | `/api/operational-memory` |
| POST | `/api/operational-memory` |
| DELETE | `/api/operational-memory/{mid}` |
| GET | `/api/operations` |
| GET | `/api/audit` |
| GET | `/api/settings` |
| PUT | `/api/settings/limits` |
| POST | `/api/settings/models` |
| PUT | `/api/settings/models/{mid}` |
| PATCH | `/api/settings/providers/{pid}` |
| POST | `/api/settings/providers/{pid}/test` |
| POST | `/api/settings/backups` |
| GET | `/api/search` |
