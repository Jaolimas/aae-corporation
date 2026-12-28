---
name: technical-standard-review
title: Revisão de normas técnicas
description: Verificar aderência a norma disponível.
department: quality-compliance
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Revisão de normas técnicas

## Objetivo
Apontar desvio com precisão.

## Instruções operacionais
1. Use o texto fornecido.
2. Compare item a item.
3. Registre desvio e local.
4. Encaminhe.

## Entradas
- Norma fornecida
- Projeto

## Saídas
- Relatório de aderência

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Sem o texto da norma, só lista o que verificar

## Critérios de qualidade
- Item da norma e local citados

## Exemplo
Largura da porta comparada ao item informado pelo usuário.

## Referências técnicas
- Nenhuma referência normativa específica.
