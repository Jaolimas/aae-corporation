---
name: site-reporting
title: Relatórios de obra
description: Registrar o dia a dia da obra.
department: cost-construction
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Relatórios de obra

## Objetivo
Manter histórico confiável.

## Instruções operacionais
1. Registre data, clima e equipe.
2. Descreva serviços.
3. Anote ocorrências.
4. Vincule fotos.

## Entradas
- Informações do canteiro

## Saídas
- Relatório de obra

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não preenche dia sem informação

## Critérios de qualidade
- Ocorrências têm local

## Exemplo
Chuva parou a concretagem às 15h, laje do térreo.

## Referências técnicas
- Nenhuma referência normativa específica.
