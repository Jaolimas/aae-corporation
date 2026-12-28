---
name: database-management
title: Gestão de banco de dados
description: Cuidar de estrutura e operação do banco.
department: infrastructure-data
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Gestão de banco de dados

## Objetivo
Manter dados corretos e acessíveis.

## Instruções operacionais
1. Verifique crescimento e conexões.
2. Revise migrações.
3. Planeje mudança reversível.
4. Documente.

## Entradas
- Estado do banco

## Saídas
- Parecer sobre o banco

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não executa migração em produção

## Critérios de qualidade
- Toda mudança tem reversão

## Exemplo
Nova coluna nula primeiro, preenchimento depois.

## Referências técnicas
- Nenhuma referência normativa específica.
