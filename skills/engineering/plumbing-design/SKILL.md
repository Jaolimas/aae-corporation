---
name: plumbing-design
title: Projeto hidráulico
description: Estudar água, esgoto e pluvial.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Projeto hidráulico

## Objetivo
Conduzir água com menor interferência.

## Instruções operacionais
1. Localize pontos.
2. Defina prumadas.
3. Separe esgoto, ventilação e pluvial.
4. Verifique passagem.

## Entradas
- Planta
- Equipamentos

## Saídas
- Estudo hidráulico preliminar

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não dimensiona para execução

## Critérios de qualidade
- Prumadas têm espaço definido

## Exemplo
Prumada das suítes passa no shaft e não na viga V4.

## Referências técnicas
- ABNT NBR 5626
- ABNT NBR 8160
- ABNT NBR 10844 (confirmar edição vigente)
