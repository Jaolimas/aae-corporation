---
name: interactive-floorplans
title: Plantas interativas
description: Definir plantas navegáveis.
department: visualization
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
- model_inspect
---

# Plantas interativas

## Objetivo
Dar leitura imediata dos ambientes.

## Instruções operacionais
1. Gere a planta pelo corte do modelo.
2. Identifique ambientes.
3. Mostre área calculada.
4. Sincronize com o 3D.

## Entradas
- Scene.json

## Saídas
- Planta interativa por pavimento

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`
- `model_inspect`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Área ausente não é estimada

## Critérios de qualidade
- Paredes da planta iguais às do modelo

## Exemplo
Lavabo sem IfcSpace aparece sem nome e entra nas pendências.

## Referências técnicas
- Nenhuma referência normativa específica.
