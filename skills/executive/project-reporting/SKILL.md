---
name: project-reporting
title: Relatórios de projeto
description: Informar o andamento com precisão.
department: executive
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Relatórios de projeto

## Objetivo
Permitir decisão rápida.

## Instruções operacionais
1. Colete o estado real das tarefas.
2. Compare com o plano.
3. Destaque desvios e decisões.
4. Escreva para o leitor.

## Entradas
- Tarefas
- Cronograma
- Aprovações

## Saídas
- Relatório de progresso

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não usa percentual sem critério

## Critérios de qualidade
- Os números batem com o sistema

## Exemplo
"Arquitetura concluída, engenharia aguarda sondagem."

## Referências técnicas
- Nenhuma referência normativa específica.
