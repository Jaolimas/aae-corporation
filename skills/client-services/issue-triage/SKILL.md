---
name: issue-triage
title: Triagem de solicitações
description: Classificar e encaminhar problemas.
department: client-services
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Triagem de solicitações

## Objetivo
Levar cada caso ao responsável certo.

## Instruções operacionais
1. Resuma o problema.
2. Classifique tema e urgência.
3. Escolha o departamento.
4. Crie a passagem.

## Entradas
- Relato

## Saídas
- Encaminhamento com prioridade

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não encerra caso sem resposta

## Critérios de qualidade
- Um responsável por caso
- Risco à segurança vai como urgente

## Exemplo
Trinca relatada na obra: urgente, ENG-01 e profissional habilitado.

## Referências técnicas
- Nenhuma referência normativa específica.
