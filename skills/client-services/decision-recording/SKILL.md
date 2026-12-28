---
name: decision-recording
title: Registro de decisões
description: Guardar decisões com contexto.
department: client-services
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Registro de decisões

## Objetivo
Evitar rediscussão e dúvida futura.

## Instruções operacionais
1. Escreva a decisão em uma frase.
2. Registre quem, quando e por quê.
3. Anote alternativas recusadas.
4. Grave na memória.

## Entradas
- Decisão tomada

## Saídas
- Registro na memória do projeto

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não registra intenção como decisão

## Critérios de qualidade
- Quem e quando estão presentes

## Exemplo
Cliente aprovou piscina de borda infinita em reunião, por causa da vista.

## Referências técnicas
- Nenhuma referência normativa específica.
