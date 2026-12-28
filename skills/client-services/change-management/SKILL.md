---
name: change-management
title: Gestão de mudanças
description: Tratar alterações após aprovação.
department: client-services
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Gestão de mudanças

## Objetivo
Mostrar o impacto antes de mudar.

## Instruções operacionais
1. Descreva a mudança.
2. Liste disciplinas afetadas.
3. Estime impacto em prazo e custo com origem.
4. Peça aprovação.

## Entradas
- Pedido de alteração

## Saídas
- Análise de impacto

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não executa mudança antes da aprovação

## Critérios de qualidade
- Todas as disciplinas afetadas foram citadas

## Exemplo
Mover a escada afeta estrutura, elétrica e forro do estar.

## Referências técnicas
- Nenhuma referência normativa específica.
