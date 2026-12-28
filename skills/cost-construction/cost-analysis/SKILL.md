---
name: cost-analysis
title: Análise de custos
description: Interpretar e comparar custos.
department: cost-construction
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Análise de custos

## Objetivo
Mostrar onde o dinheiro está.

## Instruções operacionais
1. Agrupe por sistema.
2. Ordene por peso.
3. Compare cenários equivalentes.
4. Explique diferença.

## Entradas
- Orçamento

## Saídas
- Análise comparativa

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não compara escopos diferentes sem avisar

## Critérios de qualidade
- Os cenários têm o mesmo escopo

## Exemplo
Esquadrias somam 18% e concentram a incerteza.

## Referências técnicas
- Nenhuma referência normativa específica.
