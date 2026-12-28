---
name: traceability
title: Rastreabilidade
description: Ligar requisito, decisão e entrega.
department: quality-compliance
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Rastreabilidade

## Objetivo
Responder de onde veio cada decisão.

## Instruções operacionais
1. Parta do requisito.
2. Siga decisão, tarefa e documento.
3. Marque elos ausentes.
4. Relate.

## Entradas
- Requisitos
- Memória
- Documentos

## Saídas
- Matriz de rastreabilidade

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não reconstrói elo por suposição

## Critérios de qualidade
- Elos ausentes visíveis

## Exemplo
Suíte no térreo: briefing, planta v2, aprovação do cliente.

## Referências técnicas
- Nenhuma referência normativa específica.
