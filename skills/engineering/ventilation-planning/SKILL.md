---
name: ventilation-planning
title: Planejamento de ventilação
description: Estudar renovação e ventilação natural.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
- model_inspect
---

# Planejamento de ventilação

## Objetivo
Garantir ar em todos os ambientes.

## Instruções operacionais
1. Mapeie aberturas por ambiente.
2. Verifique ventilação cruzada.
3. Trate ambientes sem janela.
4. Defina exaustão.

## Entradas
- Modelo
- Ventos locais

## Saídas
- Mapa de ventilação

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`
- `model_inspect`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não atesta vazão sem cálculo

## Critérios de qualidade
- Ambientes sem abertura estão listados

## Exemplo
Lavabo interno exige exaustão mecânica.

## Referências técnicas
- Nenhuma referência normativa específica.
