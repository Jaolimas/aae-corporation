---
name: mep-bim
title: BIM de instalações
description: Verificar modelos de instalações.
department: bim
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
- model_inspect
---

# BIM de instalações

## Objetivo
Coordenar sistemas no espaço.

## Instruções operacionais
1. Confira sistemas e classes.
2. Verifique altura de forro.
3. Ligue equipamentos.
4. Liste lacunas.

## Entradas
- Modelos de instalações

## Saídas
- Relatório de instalações

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`
- `model_inspect`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não redimensiona

## Critérios de qualidade
- Todo equipamento está ligado a sistema

## Exemplo
Duto sem conexão no trecho da suíte 2.

## Referências técnicas
- Nenhuma referência normativa específica.
