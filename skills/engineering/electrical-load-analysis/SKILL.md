---
name: electrical-load-analysis
title: Análise de cargas elétricas
description: Levantar a demanda elétrica.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- cost_compute
- document_write
---

# Análise de cargas elétricas

## Objetivo
Estimar a entrada de energia.

## Instruções operacionais
1. Liste potências com ficha técnica.
2. Agrupe por uso.
3. Aplique fator só com fonte.
4. Some com cost_compute quando útil.

## Entradas
- Lista de equipamentos

## Saídas
- Quadro de cargas preliminar

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `cost_compute`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Potência ausente fica em aberto

## Critérios de qualidade
- A soma confere
- Fontes indicadas

## Exemplo
Carregador veicular sem potência informada: pendente.

## Referências técnicas
- ABNT NBR 5410 (confirmar edição vigente)
