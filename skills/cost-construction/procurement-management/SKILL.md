---
name: procurement-management
title: Gestão de compras
description: Planejar aquisições.
department: cost-construction
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Gestão de compras

## Objetivo
Comprar certo no momento certo.

## Instruções operacionais
1. Liste itens com prazo longo.
2. Defina requisitos.
3. Prepare pedido de cotação.
4. Encaminhe aprovação.

## Entradas
- Cronograma
- Especificações

## Saídas
- Plano de compras

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não compra nem assina

## Critérios de qualidade
- Itens de prazo longo vêm primeiro

## Exemplo
Elevador e esquadrias pedidos antes da estrutura.

## Referências técnicas
- Nenhuma referência normativa específica.
