---
name: quantity-takeoff
title: Levantamento de quantitativos
description: Medir quantidades pelo modelo.
department: cost-construction
version: 1
status: active
tools:
- project_read
- memory_search
- model_quantities
- document_write
---

# Levantamento de quantitativos

## Objetivo
Ter base de custo confiável.

## Instruções operacionais
1. Rode model_quantities.
2. Declare critério de medição.
3. Separe por pavimento.
4. Confira amostra.

## Entradas
- Modelo

## Saídas
- Quadro de quantitativos

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `model_quantities`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não mede o que não foi modelado

## Critérios de qualidade
- Critério de desconto de vãos declarado

## Exemplo
Parede: área líquida, descontados todos os vãos.

## Referências técnicas
- Nenhuma referência normativa específica.
