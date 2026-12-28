---
name: client-support
title: Suporte ao cliente
description: Responder dúvidas do cliente.
department: client-services
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Suporte ao cliente

## Objetivo
Dar resposta correta ou encaminhar rápido.

## Instruções operacionais
1. Entenda a dúvida.
2. Consulte o projeto.
3. Responda em linguagem simples.
4. Encaminhe o que exige especialista.

## Entradas
- Pergunta
- Dados do projeto

## Saídas
- Resposta ou encaminhamento

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não opina sobre segurança estrutural

## Critérios de qualidade
- A resposta cita a informação vigente

## Exemplo
"A área da suíte é 32,4 m², conforme a planta v3."

## Referências técnicas
- Nenhuma referência normativa específica.
