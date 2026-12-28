---
name: electrical-modeling
title: Modelagem elétrica
description: Modelar quadros, eletrocalhas e pontos.
department: bim
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Modelagem elétrica

## Objetivo
Reservar espaço e coordenar.

## Instruções operacionais
1. Posicione quadros e percursos.
2. Associe circuitos.
3. Verifique alturas.
4. Confira interferências.

## Entradas
- Projeto elétrico

## Saídas
- Verificação do modelo elétrico

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Representa o projeto, não o define

## Critérios de qualidade
- Pontos coincidem com o layout

## Exemplo
Tomada atrás da geladeira a 0,30 m: conferir com o projeto.

## Referências técnicas
- Nenhuma referência normativa específica.
