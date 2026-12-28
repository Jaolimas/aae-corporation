---
name: progress-tracking
title: Medição de progresso
description: Medir avanço físico.
department: cost-construction
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Medição de progresso

## Objetivo
Comparar planejado e realizado.

## Instruções operacionais
1. Use critério de medição por atividade.
2. Atualize progresso.
3. Recalcule o término.
4. Destaque críticos.

## Entradas
- Cronograma
- Avanço informado

## Saídas
- Curva ou quadro de avanço

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não soma percentuais sem peso

## Critérios de qualidade
- Critério igual ao do período anterior

## Exemplo
Avanço ponderado de 41%, previsto 46%.

## Referências técnicas
- Nenhuma referência normativa específica.
