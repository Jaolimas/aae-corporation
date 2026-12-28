---
name: construction-scheduling
title: Cronograma de obra
description: Montar o cronograma da obra.
department: cost-construction
version: 1
status: active
tools:
- project_read
- memory_search
- schedule_compute
- document_write
---

# Cronograma de obra

## Objetivo
Conhecer prazo e caminho crítico.

## Instruções operacionais
1. Liste atividades.
2. Obtenha durações com fonte.
3. Calcule com schedule_compute.
4. Avalie clima e entregas.

## Entradas
- Plano de obra

## Saídas
- Cronograma com caminho crítico

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `schedule_compute`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Duração sem fonte é premissa

## Critérios de qualidade
- Não há ciclo
- Crítico identificado

## Exemplo
Cura e impermeabilização estão no caminho crítico.

## Referências técnicas
- Nenhuma referência normativa específica.
