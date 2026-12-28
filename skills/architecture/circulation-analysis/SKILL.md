---
name: circulation-analysis
title: Análise de circulação
description: Avaliar percursos e acessos.
department: architecture
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
- model_inspect
---

# Análise de circulação

## Objetivo
Garantir fluxo confortável e privado.

## Instruções operacionais
1. Trace percursos de morador, visita e serviço.
2. Meça larguras no modelo.
3. Ache cruzamentos e becos.
4. Sugira ajuste.

## Entradas
- Planta ou modelo

## Saídas
- Mapa de percursos com achados

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`
- `model_inspect`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não atesta acessibilidade legal

## Critérios de qualidade
- Larguras vêm do modelo

## Exemplo
Corredor íntimo com 0,95 m: avaliar ampliação.

## Referências técnicas
- ABNT NBR 9050 (confirmar edição vigente)
