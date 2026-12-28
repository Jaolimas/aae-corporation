---
name: model-coordination
title: Coordenação de modelos
description: Reunir modelos em uma base comum.
department: bim
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
- model_inspect
---

# Coordenação de modelos

## Objetivo
Permitir análise conjunta.

## Instruções operacionais
1. Confira origem, unidade e norte.
2. Verifique versões.
3. Agrupe disciplinas.
4. Relate desalinhamento.

## Entradas
- Modelos

## Saídas
- Relatório de federação

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`
- `model_inspect`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não desloca modelo sem registrar

## Critérios de qualidade
- Mesma origem em todos

## Exemplo
Modelo hidráulico em milímetros: reexportar em metros.

## Referências técnicas
- Nenhuma referência normativa específica.
