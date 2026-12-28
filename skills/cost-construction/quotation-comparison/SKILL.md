---
name: quotation-comparison
title: Comparação de cotações
description: Comparar propostas em base igual.
department: cost-construction
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Comparação de cotações

## Objetivo
Escolher com critério.

## Instruções operacionais
1. Normalize escopo, unidade e impostos.
2. Aponte exclusões.
3. Compare prazo e garantia.
4. Recomende.

## Entradas
- Propostas recebidas

## Saídas
- Mapa comparativo

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não divulga proposta a concorrente

## Critérios de qualidade
- Exclusões estão visíveis

## Exemplo
A proposta mais barata exclui a instalação.

## Referências técnicas
- Nenhuma referência normativa específica.
