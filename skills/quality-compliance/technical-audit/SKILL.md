---
name: technical-audit
title: Auditoria técnica
description: Auditar o projeto de forma independente.
department: quality-compliance
version: 1
status: active
tools:
- project_read
- memory_search
- audit_query
- document_write
---

# Auditoria técnica

## Objetivo
Confirmar que o processo foi seguido.

## Instruções operacionais
1. Defina amostra.
2. Verifique versões e aprovações.
3. Consulte audit_query.
4. Relate com evidência.

## Entradas
- Registros
- Documentos

## Saídas
- Relatório de auditoria

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `audit_query`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não audita trabalho próprio

## Critérios de qualidade
- Toda constatação tem evidência

## Exemplo
Documento entregue na v3, aprovado na v2.

## Referências técnicas
- Nenhuma referência normativa específica.
