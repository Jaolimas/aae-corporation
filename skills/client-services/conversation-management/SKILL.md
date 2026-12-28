---
name: conversation-management
title: Condução de conversas
description: Manter diálogo claro e produtivo.
department: client-services
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Condução de conversas

## Objetivo
Obter informação sem cansar o cliente.

## Instruções operacionais
1. Abra dizendo o objetivo.
2. Faça uma pergunta por vez.
3. Resuma para confirmar.
4. Encerre com o que ficou combinado.

## Entradas
- Histórico do atendimento

## Saídas
- Roteiro ou resumo da conversa

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não pressiona
- Não responde pelo cliente

## Critérios de qualidade
- O resumo foi confirmado ou marcado como pendente

## Exemplo
"Entendi quatro suítes, uma no térreo para os pais. Está correto?"

## Referências técnicas
- Nenhuma referência normativa específica.
