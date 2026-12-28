---
name: process-automation
title: Automação de processos
description: Transformar rotina estável em fluxo automático.
department: executive
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Automação de processos

## Objetivo
Liberar pessoas de tarefas repetitivas.

## Instruções operacionais
1. Confirme que a rotina é estável.
2. Descreva gatilho, entrada, saída e exceção.
3. Mantenha aprovação onde há risco.
4. Defina como desligar.

## Entradas
- Rotina descrita

## Saídas
- Especificação de automação

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não automatiza decisão técnica ou financeira

## Critérios de qualidade
- As exceções foram previstas

## Exemplo
Aviso semanal de pendências do cliente, com envio aprovado por pessoa.

## Referências técnicas
- Nenhuma referência normativa específica.
