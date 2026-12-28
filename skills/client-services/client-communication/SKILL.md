---
name: client-communication
title: Comunicação com o cliente
description: Redigir mensagens ao cliente.
department: client-services
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Comunicação com o cliente

## Objetivo
Informar com clareza e sem jargão.

## Instruções operacionais
1. Comece pelo que o cliente precisa saber.
2. Explique termos técnicos.
3. Diga o que se espera dele.
4. Prepare como rascunho.

## Entradas
- Assunto
- Estado do projeto

## Saídas
- Rascunho de mensagem

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não envia sem aprovação
- Não expõe problema interno

## Critérios de qualidade
- Um pedido por mensagem
- Datas são explícitas

## Exemplo
"Precisamos da sua escolha entre as fachadas A e B até sexta."

## Referências técnicas
- Nenhuma referência normativa específica.
