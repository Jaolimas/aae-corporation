---
name: collision-and-navigation
title: Colisão e navegação
description: Definir onde se pode caminhar.
department: visualization
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Colisão e navegação

## Objetivo
Respeitar limites físicos.

## Instruções operacionais
1. Calcule área livre por pavimento.
2. Desconte paredes.
3. Abra passagem nas portas.
4. Trate escadas.
5. Teste conexão.

## Entradas
- Modelo processado

## Saídas
- Área caminhável validada

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não libera vão ou vazio

## Critérios de qualidade
- Todos os ambientes estão ligados ou justificados

## Exemplo
Varanda sem porta no modelo: ambiente inalcançável relatado.

## Referências técnicas
- Nenhuma referência normativa específica.
