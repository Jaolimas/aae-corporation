---
name: knowledge-retrieval
title: Recuperação de conhecimento
description: Localizar informação do projeto.
department: client-services
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Recuperação de conhecimento

## Objetivo
Responder com fonte.

## Instruções operacionais
1. Traduza a pergunta em termos de busca.
2. Consulte memória e documentos.
3. Prefira fonte aprovada.
4. Cite a origem.

## Entradas
- Pergunta

## Saídas
- Trechos relevantes com fonte

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não responde de memória do modelo sobre o projeto

## Critérios de qualidade
- A fonte foi citada

## Exemplo
Material do piso: decisão registrada na aprovação de interiores.

## Referências técnicas
- Nenhuma referência normativa específica.
