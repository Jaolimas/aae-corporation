---
name: task-handoff
title: Passagem de tarefa
description: Transferir trabalho a outro agente por meio do NEXUS.
department: core
version: 1
status: active
tools:
- project_read
- memory_search
- handoff_request
---

# Passagem de tarefa

## Objetivo
Garantir continuidade sem perda de contexto nem duplicação.

## Instruções operacionais
1. Confirme que a tarefa foge da sua competência ou depende de outra disciplina.
2. Descreva objetivo, entregável e critério de aceitação.
3. Anexe as referências usadas.
4. Registre a passagem com handoff_request.

## Entradas
- Resultado parcial
- Agente de destino

## Saídas
- Solicitação de tarefa registrada no NEXUS

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `handoff_request`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não passa adiante o que é da própria função
- Não cria cadeia de passagens sem fim

## Critérios de qualidade
- O pedido tem um único responsável
- O critério de aceitação é verificável

## Exemplo
ENG-02 encontra viga sobre janela e pede a ARC-04 a revisão da altura do vão.

## Referências técnicas
- Nenhuma referência normativa específica.
