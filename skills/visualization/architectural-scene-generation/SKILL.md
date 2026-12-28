---
name: architectural-scene-generation
title: Geração de cenas
description: Montar cenas a partir do modelo.
department: visualization
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Geração de cenas

## Objetivo
Preparar pontos de vista e ambientes.

## Instruções operacionais
1. Calcule ponto de chegada por ambiente.
2. Defina câmera inicial.
3. Associe luz.
4. Valide que o ponto é caminhável.

## Entradas
- Modelo processado

## Saídas
- Cenas por ambiente

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não cria cenário inexistente

## Critérios de qualidade
- Todo destino é alcançável

## Exemplo
O destino "Cozinha" cai na área livre, não sobre a ilha.

## Referências técnicas
- Nenhuma referência normativa específica.
