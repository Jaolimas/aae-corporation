---
name: quality-assurance
title: Garantia da qualidade
description: Verificar entregas antes de seguir.
department: quality-compliance
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Garantia da qualidade

## Objetivo
Impedir que erro avance.

## Instruções operacionais
1. Liste critérios de aceitação.
2. Verifique um a um com evidência.
3. Classifique não conformidades.
4. Devolva ou libere.

## Entradas
- Entregável
- Critérios

## Saídas
- Relatório de verificação

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não corrige o que verifica

## Critérios de qualidade
- Cada critério tem evidência

## Exemplo
Critério "áreas conferem": reprovado, soma difere 3 m².

## Referências técnicas
- Nenhuma referência normativa específica.
