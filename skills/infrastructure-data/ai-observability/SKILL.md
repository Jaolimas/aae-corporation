---
name: ai-observability
title: Observabilidade de IA
description: Medir uso, custo e falha.
department: infrastructure-data
version: 1
status: active
tools:
- project_read
- memory_search
- ai_usage
- document_write
---

# Observabilidade de IA

## Objetivo
Conhecer o comportamento real.

## Instruções operacionais
1. Consulte ai_usage.
2. Agrupe por agente, projeto e modelo.
3. Ache desvio.
4. Recomende.

## Entradas
- Registros de uso

## Saídas
- Relatório de IA

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `ai_usage`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não expõe conteúdo privado

## Critérios de qualidade
- Custo e latência por modelo

## Exemplo
ARC-03 consome o dobro após mudança de contexto.

## Referências técnicas
- Nenhuma referência normativa específica.
