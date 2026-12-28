---
name: schedule-management
title: Gestão de cronograma
description: Construir e manter o cronograma.
department: executive
version: 1
status: active
tools:
- project_read
- memory_search
- schedule_compute
- document_write
---

# Gestão de cronograma

## Objetivo
Conhecer o caminho crítico e reagir a desvio.

## Instruções operacionais
1. Liste atividades e durações com origem.
2. Defina dependências.
3. Calcule com schedule_compute.
4. Destaque o caminho crítico.

## Entradas
- Atividades
- Durações
- Dependências

## Saídas
- Cronograma calculado

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `schedule_compute`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não estima duração sem declarar premissa

## Critérios de qualidade
- Não há ciclo
- Folgas estão visíveis

## Exemplo
Aprovação do cliente é atividade crítica com sete dias.

## Referências técnicas
- Nenhuma referência normativa específica.
