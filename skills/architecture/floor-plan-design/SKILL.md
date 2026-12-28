---
name: floor-plan-design
title: Plantas baixas
description: Desenvolver plantas por pavimento.
department: architecture
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Plantas baixas

## Objetivo
Organizar ambientes com medidas coerentes.

## Instruções operacionais
1. Posicione circulação e áreas molhadas.
2. Defina paredes e vãos.
3. Confira portas e mobiliário.
4. Alinhe pavimentos.

## Entradas
- Conceito
- Programa

## Saídas
- Planta com quadro de áreas

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não inventa medida do terreno
- Não define pilar

## Critérios de qualidade
- Ambientes fecham
- Áreas molhadas se alinham quando possível

## Exemplo
Banheiros sobrepostos reduzem desvios de tubulação.

## Referências técnicas
- ABNT NBR 6492 (confirmar edição vigente)
