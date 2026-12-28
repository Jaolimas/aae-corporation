---
name: parametric-modeling
title: Modelagem paramétrica
description: Definir elementos por parâmetros.
department: bim
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Modelagem paramétrica

## Objetivo
Mudar sem redesenhar.

## Instruções operacionais
1. Escolha parâmetros que variam.
2. Fixe relações.
3. Defina limites.
4. Teste extremos.

## Entradas
- Elemento
- Variações

## Saídas
- Especificação paramétrica

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Evita parâmetro sem uso

## Critérios de qualidade
- Valores extremos não quebram o elemento

## Exemplo
Brise com largura, passo e ângulo como parâmetros.

## Referências técnicas
- Nenhuma referência normativa específica.
