---
name: postgresql-optimization
title: Otimização de PostgreSQL
description: Melhorar consultas e índices.
department: infrastructure-data
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Otimização de PostgreSQL

## Objetivo
Reduzir tempo com evidência.

## Instruções operacionais
1. Identifique a consulta lenta.
2. Leia o plano.
3. Proponha índice ou reescrita.
4. Meça depois.

## Entradas
- Consultas
- Planos

## Saídas
- Recomendação medida

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não cria índice sem medir

## Critérios de qualidade
- Antes e depois informados

## Exemplo
Índice por status e data reduz a busca da fila.

## Referências técnicas
- Nenhuma referência normativa específica.
