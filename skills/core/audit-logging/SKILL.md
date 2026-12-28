---
name: audit-logging
title: Registro de auditoria
description: Deixar rastro das ações relevantes.
department: core
version: 1
status: active
tools:
- project_read
- memory_search
---

# Registro de auditoria

## Objetivo
Permitir reconstruir quem fez o quê, quando e com base em quê.

## Instruções operacionais
1. Descreva a ação no resultado da tarefa.
2. Cite fontes e versões.
3. Registre premissas e desvios.
4. Nunca edite registro anterior.

## Entradas
- Ações executadas

## Saídas
- Resultado com fontes, premissas e desvios

## Ferramentas permitidas
- `project_read`
- `memory_search`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não inclui senha, chave ou dado pessoal desnecessário

## Critérios de qualidade
- Uma terceira pessoa consegue refazer o raciocínio

## Exemplo
"Área calculada a partir de modelo.ifc v2; terraço excluído por não ser coberto."

## Referências técnicas
- Nenhuma referência normativa específica.
