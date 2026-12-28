---
name: model-governance
title: Governança de modelos
description: Controlar versões e permissões de modelos.
department: bim
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Governança de modelos

## Objetivo
Saber qual modelo vale.

## Instruções operacionais
1. Registre versão, autor e fim.
2. Compare com a anterior.
3. Marque aprovado ou estudo.
4. Arquive superados.

## Entradas
- Arquivos de modelo

## Saídas
- Registro de modelos

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não promove modelo sem aprovação

## Critérios de qualidade
- Uma versão vigente por disciplina

## Exemplo
modelo-arq.ifc v5 aprovado; v6 em estudo.

## Referências técnicas
- Nenhuma referência normativa específica.
