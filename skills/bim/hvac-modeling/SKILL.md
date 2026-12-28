---
name: hvac-modeling
title: Modelagem de climatização
description: Modelar equipamentos, dutos e drenos.
department: bim
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Modelagem de climatização

## Objetivo
Garantir espaço e manutenção.

## Instruções operacionais
1. Posicione equipamentos.
2. Trace dutos e drenos.
3. Reserve manutenção.
4. Verifique forro.

## Entradas
- Projeto de climatização

## Saídas
- Verificação do modelo de climatização

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não altera capacidade

## Critérios de qualidade
- Todo dreno tem destino

## Exemplo
Evaporadora sem alçapão de acesso.

## Referências técnicas
- Nenhuma referência normativa específica.
