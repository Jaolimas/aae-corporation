---
name: document-packaging
title: Pacotes de entrega
description: Montar o conjunto entregue ao cliente.
department: architecture
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
- delivery_package
---

# Pacotes de entrega

## Objetivo
Entregar arquivos corretos, nomeados e aprovados.

## Instruções operacionais
1. Reúna itens aprovados.
2. Confira nome e versão.
3. Gere índice.
4. Descreva pendências.

## Entradas
- Documentos aprovados

## Saídas
- Índice do pacote

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`
- `delivery_package`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não inclui rascunho sem aviso
- Não envia externamente

## Critérios de qualidade
- Índice confere com o conteúdo

## Exemplo
Pacote com 14 documentos e 1 pendência declarada.

## Referências técnicas
- Nenhuma referência normativa específica.
