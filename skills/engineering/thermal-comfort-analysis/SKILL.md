---
name: thermal-comfort-analysis
title: Análise de conforto térmico
description: Avaliar calor e frio nos ambientes.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
- solar_study
---

# Análise de conforto térmico

## Objetivo
Priorizar soluções passivas.

## Instruções operacionais
1. Use o estudo solar.
2. Identifique fachadas críticas.
3. Avalie sombra, massa e vidro.
4. Recomende medidas.

## Entradas
- Orientação
- Materiais

## Saídas
- Diagnóstico térmico qualitativo

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`
- `solar_study`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não informa temperatura sem simulação

## Critérios de qualidade
- Fachadas críticas citam horário

## Exemplo
Estar a oeste: sombra externa antes de aumentar o ar condicionado.

## Referências técnicas
- ABNT NBR 15220
- ABNT NBR 15575 (confirmar edição vigente)
