---
name: operations-management
title: Gestão de operações
description: Manter o fluxo diário de trabalho.
department: executive
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Gestão de operações

## Objetivo
Reduzir espera e bloqueio.

## Instruções operacionais
1. Liste tarefas em execução e paradas.
2. Classifique a causa da parada.
3. Acione quem desbloqueia.
4. Registre a ação.

## Entradas
- Fila de tarefas
- Alertas

## Saídas
- Quadro operacional com ações

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não altera entregável técnico

## Critérios de qualidade
- Todo bloqueio tem dono
- A causa é específica

## Exemplo
Sete tarefas aguardam resposta do cliente: consolidar em uma única consulta.

## Referências técnicas
- Nenhuma referência normativa específica.
