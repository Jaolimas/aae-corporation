---
name: plumbing-modeling
title: Modelagem hidráulica
description: Modelar tubulações e prumadas.
department: bim
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Modelagem hidráulica

## Objetivo
Garantir passagem e caimento.

## Instruções operacionais
1. Modele por sistema.
2. Aplique caimento do projeto.
3. Verifique prumadas.
4. Confira acesso.

## Entradas
- Projeto hidráulico

## Saídas
- Verificação do modelo hidráulico

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não escolhe diâmetro

## Critérios de qualidade
- Caimentos coerentes com o projeto

## Exemplo
Esgoto horizontal sem caimento no trecho H3.

## Referências técnicas
- Nenhuma referência normativa específica.
