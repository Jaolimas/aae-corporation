---
name: data-integrity
title: Integridade de dados
description: Verificar consistência.
department: infrastructure-data
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Integridade de dados

## Objetivo
Achar dado órfão ou contraditório.

## Instruções operacionais
1. Defina regras.
2. Rode verificações de leitura.
3. Classifique.
4. Proponha correção.

## Entradas
- Regras
- Dados

## Saídas
- Relatório de integridade

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não corrige sem aprovação

## Critérios de qualidade
- Contagem e exemplos por regra

## Exemplo
Dois arquivos no banco sem objeto no armazenamento.

## Referências técnicas
- Nenhuma referência normativa específica.
