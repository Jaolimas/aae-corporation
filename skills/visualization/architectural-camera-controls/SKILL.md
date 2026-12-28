---
name: architectural-camera-controls
title: Controles de câmera
description: Definir órbita, isometria e passeio.
department: visualization
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Controles de câmera

## Objetivo
Navegar sem se perder.

## Instruções operacionais
1. Limite ângulos e distância.
2. Enquadre a seleção.
3. Suavize a transição.
4. Respeite movimento reduzido.

## Entradas
- Limites da cena

## Saídas
- Parâmetros de câmera

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- A câmera não entra no solo

## Critérios de qualidade
- Voltar ao início é sempre possível

## Exemplo
Um toque em "Isométrica" recompõe a casa inteira.

## Referências técnicas
- Nenhuma referência normativa específica.
