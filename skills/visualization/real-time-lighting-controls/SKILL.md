---
name: real-time-lighting-controls
title: Controles de iluminação
description: Definir luz dinâmica e comandos.
department: visualization
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Controles de iluminação

## Objetivo
Mostrar a casa em diferentes momentos.

## Instruções operacionais
1. Calcule sol por local e norte.
2. Crie dia, pôr do sol e noite.
3. Ligue comandos aos dispositivos.
4. Limite luzes ativas.

## Entradas
- Dispositivos
- Localização

## Saídas
- Modos e controles de luz

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Só controla dispositivo existente

## Critérios de qualidade
- A noite usa luz do projeto

## Exemplo
Sem coordenadas, o sol é ilustrativo e isso é informado.

## Referências técnicas
- Nenhuma referência normativa específica.
