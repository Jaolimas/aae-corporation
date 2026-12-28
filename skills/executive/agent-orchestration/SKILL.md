---
name: agent-orchestration
title: Orquestração de agentes
description: Dividir trabalho entre agentes com o menor número de envolvidos.
department: executive
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Orquestração de agentes

## Objetivo
Obter o entregável sem duplicação.

## Instruções operacionais
1. Quebre o pedido em entregáveis.
2. Escolha um responsável por entregável.
3. Declare só dependências reais.
4. Defina onde há aprovação.

## Entradas
- Pedido
- Catálogo de agentes

## Saídas
- Plano de subtarefas

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não ativa agente sem função no pedido
- Não cria agente novo

## Critérios de qualidade
- Toda subtarefa tem critério de aceitação
- Não há ciclo de dependência

## Exemplo
Pedido de nova fachada ativa ARC-04 e VIS-02, não o departamento inteiro.

## Referências técnicas
- Nenhuma referência normativa específica.
