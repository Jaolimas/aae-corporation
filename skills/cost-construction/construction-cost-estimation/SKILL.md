---
name: construction-cost-estimation
title: Estimativa de custos
description: Estimar o custo da construção.
department: cost-construction
version: 1
status: active
tools:
- project_read
- memory_search
- cost_compute
- document_write
---

# Estimativa de custos

## Objetivo
Dar ordem de grandeza honesta.

## Instruções operacionais
1. Obtenha quantitativos.
2. Aplique só custo com fonte e data.
3. Calcule com cost_compute.
4. Liste itens sem cotação.

## Entradas
- Quantitativos
- Cotações

## Saídas
- Estimativa com cobertura informada

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `cost_compute`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não inventa custo unitário

## Critérios de qualidade
- Percentual sem cotação informado

## Exemplo
Estimativa cobre 62% dos itens; esquadrias sem cotação.

## Referências técnicas
- Nenhuma referência normativa específica.
