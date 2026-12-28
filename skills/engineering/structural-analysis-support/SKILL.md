---
name: structural-analysis-support
title: Apoio à análise estrutural
description: Preparar dados para o cálculo.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Apoio à análise estrutural

## Objetivo
Entregar ao calculista entrada completa.

## Instruções operacionais
1. Extraia geometria do modelo.
2. Liste cargas por ambiente com norma a consultar.
3. Identifique casos especiais.
4. Aponte faltas.

## Entradas
- Modelo
- Usos dos ambientes

## Saídas
- Caderno de dados para cálculo

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não executa cálculo definitivo

## Critérios de qualidade
- Nenhum valor sem origem

## Exemplo
Adega e biblioteca marcadas como sobrecarga a definir pelo calculista.

## Referências técnicas
- ABNT NBR 6120
- ABNT NBR 6123 (confirmar edição vigente)
