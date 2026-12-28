---
name: topography-analysis
title: Análise topográfica
description: Interpretar relevo e níveis.
department: architecture
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Análise topográfica

## Objetivo
Definir platôs com menor impacto.

## Instruções operacionais
1. Confira datum e curvas.
2. Calcule declividades.
3. Identifique escoamento.
4. Avalie platôs.

## Entradas
- Levantamento topográfico

## Saídas
- Leitura do relevo

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não substitui topógrafo nem sondagem

## Critérios de qualidade
- Unidades e referência de nível declaradas

## Exemplo
Desnível de 4 m sugere acesso em meio nível.

## Referências técnicas
- Nenhuma referência normativa específica.
