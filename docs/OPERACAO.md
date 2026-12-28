# Guia de operação

Vale para o programa instalado e para o servidor. O que muda no programa instalado (entrada, backup, atualização) está em [Instalação](INSTALACAO.md). As partes que citam `.env`, OneDrive, pessoas e comandos são só do servidor.

## Começar um projeto

1. **Projetos, Clientes:** cadastre o cliente.
2. **Novo projeto:** informe nome e cliente. Latitude e longitude ligam o estudo solar.
3. **Briefing:** preencha só o que foi confirmado. Campo vazio é tratado como dado ausente.
4. **Trabalho:** inicie "Novo cliente". As etapas aparecem e avançam conforme as dependências.
5. **Aprovações:** decida o que espera por você. Rejeitar exige justificativa e devolve o trabalho para revisão.

## Quando uma tarefa para

| Situação | O que fazer |
|---|---|
| Bloqueada | Leia o motivo na tarefa. Normalmente a IA não está conectada ou o limite de gasto foi atingido |
| Aguardando informação | Responda à pergunta do agente na própria tarefa |
| Falhou | "Tentar de novo" ou "Entregar manualmente" |
| Aguardando aprovação | Abra a aprovação. Se não puder decidir, a tela diz por quê |

## Gerar a experiência 3D

1. Em **Arquivos**, envie o modelo em IFC para "Modelos BIM". RVT precisa ser exportado do Revit em IFC; DWG é guardado, mas não lido.
2. Peça a aprovação do modelo. Sem ela, a experiência sai marcada como "Prévia aproximada".
3. Em **Experiência**, gere a versão e abra o relatório de fidelidade.
4. "Pedir publicação" libera para o cliente depois da aprovação.

Para melhores resultados, o IFC deve ter `IfcSpace` em cada ambiente, portas e janelas hospedadas em paredes, e localização e norte do terreno.

Cada leitura tem limite de 180 segundos e 4 GB de memória. Se um arquivo legítimo passar disso, exporte só a arquitetura ou aumente `MODEL_TIMEOUT_S` e `MODEL_MEMORY_MB` no `.env`. O servidor lê até dois modelos ao mesmo tempo, então reserve memória para os dois.

## Duas pessoas no mesmo briefing, orçamento ou cronograma

Quem salva depois recebe um aviso com quem salvou, quando e o que mudou. Dá para voltar à edição, descartar a própria versão ou gravar por cima.

## Pessoas

| Perfil | Pode |
|---|---|
| Administrador | Tudo, inclusive pessoas, modelos e ações destrutivas |
| Direção | Todos os projetos, finanças e publicação |
| Gestão de projetos | Conduz os projetos de que participa |
| Profissional habilitado | Aprova documentos técnicos, com CREA ou CAU cadastrado |
| Equipe | Trabalha nos projetos de que participa |
| Cliente | Vê o que foi aprovado e decide o que lhe cabe |

## Backup

Defina `BACKUP_DIR` no `.env` para o backup diário. Cada arquivo ZIP traz o banco e os arquivos dos projetos. Também é possível gerar um em Configurações, Backups. Copie-os para fora da máquina: um backup no mesmo disco não protege contra a perda do disco.

Restaurar exige um banco vazio, para nunca sobrescrever dados:

```powershell
& $HOME\.aae\venv\Scripts\python.exe -m aae.cli restore C:\backups\aae-AAAAMMDD-HHMMSS.zip --target postgresql://usuario:senha@servidor:5432/banco_novo
```

Depois aponte `DATABASE_URL` para o banco restaurado. Ensaie a restauração antes de precisar dela.

## OneDrive

A pasta do projeto está no OneDrive. Por padrão, os arquivos dos clientes vão para `storage/projects`, dentro dela, e portanto **são enviados para a nuvem da Microsoft**. Para evitar isso, defina no `.env` uma pasta fora do OneDrive antes de cadastrar clientes:

```
STORAGE_ROOT=C:/AAE/projetos
```

## Monitoramento

- **Operações, Sistema e custos:** banco, worker, fila, armazenamento, último backup e gasto de IA.
- **Operações, Auditoria:** quem fez o quê e quando.
- A API escreve um registro JSON por linha na saída, com identificador da requisição.
- `GET /api/health` responde sem login, para monitores externos.

## Comandos

`python -m aae.cli` aceita `serve`, `worker`, `migrate`, `create-admin`, `seed-demo`, `backup`, `restore` e `validate`. `desktop` e `desktop-restore` são usados pelo programa instalado. Rode `validate` depois de editar agentes, skills ou workflows, e `python scripts/gerar_docs.py` para atualizar as listas.

## Variáveis de ambiente

Todas estão explicadas em [.env.example](../.env.example).
