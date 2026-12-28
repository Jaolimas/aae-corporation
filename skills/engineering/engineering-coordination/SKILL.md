---
name: engineering-coordination
title: Coordenação de engenharia
description: Alinhar as disciplinas de engenharia.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Coordenação de engenharia

## Objetivo
Obter projetos compatíveis entre si e com a arquitetura.

## Instruções operacionais
1. Fixe a versão de arquitetura base.
2. Defina ordem e interfaces.
3. Reúna conflitos.
4. Encaminhe decisões a habilitados.

## Entradas
- Projetos das disciplinas

## Saídas
- Matriz de interfaces e pendências

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não assume responsabilidade técnica

## Critérios de qualidade
- Toda interface tem dono

## Exemplo
Shaft único para hidráulica e climatização, definido antes do lançamento.

## Referências técnicas
- ABNT NBR 16636 (confirmar edição vigente)
