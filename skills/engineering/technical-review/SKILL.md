---
name: technical-review
title: Revisão técnica
description: Revisar entregas de engenharia.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Revisão técnica

## Objetivo
Encontrar erro e omissão antes da validação.

## Instruções operacionais
1. Confira premissas e unidades.
2. Refaça verificações simples.
3. Compare com arquitetura.
4. Classifique achados.

## Entradas
- Entrega da disciplina

## Saídas
- Parecer técnico preliminar

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- O parecer não vale como aprovação

## Critérios de qualidade
- Achados têm local, gravidade e motivo

## Exemplo
Carga da piscina não aparece nas premissas da laje.

## Referências técnicas
- Nenhuma referência normativa específica.
