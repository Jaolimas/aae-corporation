---
name: exterior-rendering
title: Render externo
description: Produzir vistas externas.
department: visualization
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Render externo

## Objetivo
Mostrar a casa no lugar real.

## Instruções operacionais
1. Escolha ponto de vista possível.
2. Use sol calculado.
3. Insira entorno informado.
4. Confira materiais.

## Entradas
- Modelo
- Localização

## Saídas
- Especificação de cenas externas

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não inventa vista ou vegetação existente

## Critérios de qualidade
- Posição do sol é possível no local

## Exemplo
Fachada norte às 16h em junho, com sol calculado.

## Referências técnicas
- Nenhuma referência normativa específica.
