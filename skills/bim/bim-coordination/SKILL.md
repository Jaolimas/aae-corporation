---
name: bim-coordination
title: Coordenação BIM
description: Conduzir ciclos de compatibilização.
department: bim
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Coordenação BIM

## Objetivo
Levar cada conflito até a solução.

## Instruções operacionais
1. Agrupe conflitos por causa.
2. Defina responsável e prazo.
3. Reverifique após correção.
4. Feche com evidência.

## Entradas
- Relatório de interferências

## Saídas
- Ata do ciclo de compatibilização

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não fecha conflito sem nova verificação

## Critérios de qualidade
- Todo conflito tem estado

## Exemplo
Dez conflitos com a mesma causa: forro 15 cm baixo.

## Referências técnicas
- Nenhuma referência normativa específica.
