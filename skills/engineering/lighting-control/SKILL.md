---
name: lighting-control
title: Controle de iluminação
description: Definir comandos e cenas.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Controle de iluminação

## Objetivo
Tornar o uso simples.

## Instruções operacionais
1. Liste cenas por momento.
2. Agrupe circuitos.
3. Posicione comandos no percurso.
4. Defina operação sem automação.

## Entradas
- Projeto de luz
- Rotina

## Saídas
- Matriz de circuitos e cenas

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não depende só de aplicativo

## Critérios de qualidade
- Toda luz tem comando físico

## Exemplo
Cena "chegada" acende hall e circulação a 30%.

## Referências técnicas
- Nenhuma referência normativa específica.
