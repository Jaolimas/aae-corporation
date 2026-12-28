---
name: architectural-visual-fidelity
title: Fidelidade visual
description: Comparar experiência e origem.
department: visualization
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Fidelidade visual

## Objetivo
Garantir que nada foi inventado.

## Instruções operacionais
1. Compare contagens e áreas.
2. Liste aproximações.
3. Classifique a fidelidade.
4. Exiba o aviso correto.

## Entradas
- Modelo
- Experiência

## Saídas
- Relatório de fidelidade

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Nunca declara modelo executivo

## Critérios de qualidade
- Desvio de área informado

## Exemplo
Áreas conferem com desvio menor que 0,5%.

## Referências técnicas
- Nenhuma referência normativa específica.
