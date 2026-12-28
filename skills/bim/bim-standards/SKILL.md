---
name: bim-standards
title: Padrões BIM
description: Definir nomenclatura, classes e atributos.
department: bim
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Padrões BIM

## Objetivo
Permitir troca sem perda.

## Instruções operacionais
1. Defina nomes e classificação.
2. Liste atributos por classe.
3. Padronize origem e unidade.
4. Publique exemplos.

## Entradas
- Usos do modelo

## Saídas
- Padrão BIM do projeto

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não cria padrão incompatível com IFC

## Critérios de qualidade
- Um terceiro modela igual

## Exemplo
Todo ambiente é IfcSpace com nome e número.

## Referências técnicas
- ISO 16739-1
- ABNT NBR 15965 (confirmar edição vigente)
