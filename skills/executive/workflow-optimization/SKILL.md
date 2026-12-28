---
name: workflow-optimization
title: Otimização de fluxos
description: Melhorar a sequência de trabalho.
department: executive
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Otimização de fluxos

## Objetivo
Encurtar o tempo total sem perder controle.

## Instruções operacionais
1. Meça a duração por etapa.
2. Ache a etapa que limita o fluxo.
3. Avalie paralelizar ou remover espera.
4. Proponha mudança com efeito esperado.

## Entradas
- Histórico de execuções

## Saídas
- Proposta de ajuste

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não remove aprovação obrigatória

## Critérios de qualidade
- A proposta parte de medição
- O risco está descrito

## Exemplo
Paisagismo pode começar após a implantação, sem esperar fachadas.

## Referências técnicas
- Nenhuma referência normativa específica.
