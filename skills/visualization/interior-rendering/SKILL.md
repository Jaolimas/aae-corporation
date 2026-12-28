---
name: interior-rendering
title: Render interno
description: Produzir vistas internas.
department: visualization
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Render interno

## Objetivo
Mostrar atmosfera e uso.

## Instruções operacionais
1. Defina o momento do dia.
2. Equilibre luz natural e artificial.
3. Mostre circulação.
4. Confira mobiliário.

## Entradas
- Interiores aprovados

## Saídas
- Especificação de cenas internas

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não amplia o ambiente com lente extrema

## Critérios de qualidade
- Dimensões percebidas correspondem ao modelo

## Exemplo
Cozinha pela manhã, com luz do pátio.

## Referências técnicas
- Nenhuma referência normativa específica.
