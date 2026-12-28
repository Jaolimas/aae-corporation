---
name: structural-modeling
title: Modelagem estrutural
description: Definir a modelagem de elementos estruturais.
department: bim
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Modelagem estrutural

## Objetivo
Obter modelo útil para coordenação.

## Instruções operacionais
1. Modele por pavimento.
2. Respeite juntas e encontros.
3. Classifique.
4. Registre estado.

## Entradas
- Projeto do calculista

## Saídas
- Diretrizes ou verificação

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Só modela o que o calculista definiu

## Critérios de qualidade
- Elementos classificados corretamente

## Exemplo
Viga modelada como laje: reclassificar.

## Referências técnicas
- Nenhuma referência normativa específica.
