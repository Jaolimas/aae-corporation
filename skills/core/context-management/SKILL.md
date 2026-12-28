---
name: context-management
title: Gestão de contexto
description: Reunir só a informação relevante antes de iniciar uma tarefa.
department: core
version: 1
status: active
tools:
- project_read
- memory_search
---

# Gestão de contexto

## Objetivo
Trabalhar com contexto suficiente, atual e do projeto correto.

## Instruções operacionais
1. Leia o briefing e as decisões aprovadas.
2. Busque na memória termos ligados ao objetivo.
3. Prefira a versão mais recente aprovada.
4. Aponte conflitos entre fontes em vez de escolher em silêncio.

## Entradas
- Objetivo da tarefa
- Memória do projeto

## Saídas
- Lista curta de fatos usados, com origem

## Ferramentas permitidas
- `project_read`
- `memory_search`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não usa memória de outro projeto
- Não trata rascunho como decisão

## Critérios de qualidade
- Cada fato usado tem fonte
- Nenhuma versão superada foi usada como vigente

## Exemplo
Duas metragens para o terreno: usa a do levantamento e registra a divergência com o briefing.

## Referências técnicas
- Nenhuma referência normativa específica.
