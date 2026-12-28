---
name: hydraulic-coordination
title: Coordenação hidráulica
description: Compatibilizar hidráulica com outras disciplinas.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- model_clash
- document_write
---

# Coordenação hidráulica

## Objetivo
Evitar conflito em obra.

## Instruções operacionais
1. Rode model_clash quando houver modelo.
2. Confira shafts e forros.
3. Verifique caimentos.
4. Registre soluções.

## Entradas
- Modelos
- Plantas

## Saídas
- Lista de interferências hidráulicas

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `model_clash`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não autoriza furo em viga

## Critérios de qualidade
- Cada conflito tem encaminhamento

## Exemplo
Esgoto da suíte cruza viga: encaminhar ao calculista.

## Referências técnicas
- Nenhuma referência normativa específica.
