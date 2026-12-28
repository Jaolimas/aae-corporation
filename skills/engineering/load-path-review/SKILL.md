---
name: load-path-review
title: Revisão do caminho de cargas
description: Verificar a continuidade dos apoios.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Revisão do caminho de cargas

## Objetivo
Achar interrupções antes do cálculo.

## Instruções operacionais
1. Percorra da cobertura à fundação.
2. Compare apoios entre pavimentos.
3. Marque transições.
4. Descreva alternativa.

## Entradas
- Modelo estrutural ou planta

## Saídas
- Mapa de descontinuidades

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Avaliação visual, não cálculo

## Critérios de qualidade
- Todo pavimento foi percorrido

## Exemplo
Parede do segundo pavimento sem apoio sobre o estar.

## Referências técnicas
- Nenhuma referência normativa específica.
