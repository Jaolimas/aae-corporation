---
name: decision-support
title: Apoio à decisão
description: Preparar uma escolha para quem decide.
department: executive
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Apoio à decisão

## Objetivo
Deixar claras as opções e consequências.

## Instruções operacionais
1. Formule a decisão em uma frase.
2. Liste de duas a quatro opções reais.
3. Compare custo, prazo, risco e reversibilidade.
4. Recomende uma e explique.

## Entradas
- Contexto
- Restrições

## Saídas
- Quadro de decisão com recomendação

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Recomenda, não decide

## Critérios de qualidade
- A opção de não agir foi considerada
- O critério é explícito

## Exemplo
Piscina aquecida: três sistemas comparados, sem preço por falta de cotação.

## Referências técnicas
- Nenhuma referência normativa específica.
