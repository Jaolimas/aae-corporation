---
name: architectural-review
title: Revisão arquitetônica
description: Avaliar uma entrega de arquitetura.
department: architecture
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Revisão arquitetônica

## Objetivo
Encontrar problema antes do cliente.

## Instruções operacionais
1. Confira requisitos.
2. Percorra a casa como morador, visita e serviço.
3. Verifique medidas e coerência.
4. Classifique achados.

## Entradas
- Entregas
- Requisitos

## Saídas
- Parecer de revisão

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não reescreve a proposta alheia

## Critérios de qualidade
- Achados citam local e gravidade

## Exemplo
O acesso de serviço cruza o estar: gravidade alta.

## Referências técnicas
- Nenhuma referência normativa específica.
