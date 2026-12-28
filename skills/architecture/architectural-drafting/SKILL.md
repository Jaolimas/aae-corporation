---
name: architectural-drafting
title: Desenho arquitetônico
description: Especificar desenhos de arquitetura.
department: architecture
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Desenho arquitetônico

## Objetivo
Comunicar o projeto sem ambiguidade.

## Instruções operacionais
1. Escolha vistas e escalas.
2. Defina cotas e níveis.
3. Identifique ambientes e esquadrias.
4. Confira entre vistas.

## Entradas
- Modelo ou estudo aprovado

## Saídas
- Lista e especificação de desenhos

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não emite prancha definitiva

## Critérios de qualidade
- Toda cota tem origem no modelo

## Exemplo
Corte pela escada mostra pé-direito e viga.

## Referências técnicas
- ABNT NBR 6492 (confirmar edição vigente)
