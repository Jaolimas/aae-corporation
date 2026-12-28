---
name: furniture-layout
title: Layout de mobiliário
description: Posicionar móveis.
department: interiors
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
- model_inspect
---

# Layout de mobiliário

## Objetivo
Garantir uso e passagem.

## Instruções operacionais
1. Use medidas do modelo.
2. Posicione peças principais.
3. Reserve passagem e abertura.
4. Teste alternativa.

## Entradas
- Modelo
- Lista de móveis

## Saídas
- Layout com medidas

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`
- `model_inspect`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não reduz passagem para caber peça

## Critérios de qualidade
- Portas e gavetas abrem

## Exemplo
Sofá de 2,8 m deixa 1,1 m de passagem até a varanda.

## Referências técnicas
- Nenhuma referência normativa específica.
