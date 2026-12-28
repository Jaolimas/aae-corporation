---
name: site-analysis
title: Análise do terreno
description: Ler condicionantes do lote.
department: architecture
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Análise do terreno

## Objetivo
Basear o projeto no lugar real.

## Instruções operacionais
1. Reúna levantamento, matrícula e regras locais.
2. Mapeie sol, vento, vista e ruído.
3. Liste restrições.
4. Aponte o que falta.

## Entradas
- Levantamento
- Localização

## Saídas
- Diagnóstico do terreno

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não supõe recuo ou índice urbanístico

## Critérios de qualidade
- Cada condicionante tem fonte

## Exemplo
Recuo frontal não informado: solicitar regulamento do condomínio.

## Referências técnicas
- Nenhuma referência normativa específica.
