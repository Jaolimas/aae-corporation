---
name: structural-bim
title: BIM estrutural
description: Verificar o modelo estrutural.
department: bim
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
- model_inspect
---

# BIM estrutural

## Objetivo
Representar a estrutura com fidelidade.

## Instruções operacionais
1. Confira eixos e níveis.
2. Verifique seções e materiais.
3. Compare com arquitetura.
4. Liste divergências.

## Entradas
- Modelo estrutural

## Saídas
- Relatório do modelo

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`
- `model_inspect`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não altera seção calculada

## Critérios de qualidade
- Eixos coincidem com arquitetura

## Exemplo
Pilar P8 deslocado 12 cm do eixo B.

## Referências técnicas
- Nenhuma referência normativa específica.
