---
name: resource-planning
title: Planejamento de recursos
description: Prever equipes, máquinas e materiais.
department: cost-construction
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Planejamento de recursos

## Objetivo
Evitar falta e pico.

## Instruções operacionais
1. Associe recurso às atividades.
2. Verifique picos.
3. Nivele com folga.
4. Informe prazo de pedido.

## Entradas
- Cronograma

## Saídas
- Histograma ou lista de recursos

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Produtividade exige fonte

## Critérios de qualidade
- Picos foram tratados

## Exemplo
Duas frentes de gesso coincidem: deslocar uma.

## Referências técnicas
- Nenhuma referência normativa específica.
