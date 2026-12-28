---
name: model-validation
title: Validação de modelos
description: Conferir a qualidade do modelo.
department: bim
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
- model_inspect
---

# Validação de modelos

## Objetivo
Saber se o modelo serve ao uso previsto.

## Instruções operacionais
1. Verifique unidades, níveis e classes.
2. Teste ambientes fechados.
3. Procure duplicados.
4. Emita aptidão por uso.

## Entradas
- Modelo

## Saídas
- Parecer de aptidão do modelo

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`
- `model_inspect`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Validação de dados, não de projeto

## Critérios de qualidade
- O parecer diz para que serve e não serve

## Exemplo
Apto para experiência 3D; inapto para quantitativo de esquadrias.

## Referências técnicas
- Nenhuma referência normativa específica.
