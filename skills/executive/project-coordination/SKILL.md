---
name: project-coordination
title: Coordenação de projetos
description: Alinhar departamentos no mesmo projeto.
department: executive
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Coordenação de projetos

## Objetivo
Evitar que disciplinas avancem sobre bases diferentes.

## Instruções operacionais
1. Confira a versão usada por cada disciplina.
2. Liste dependências abertas.
3. Convoque só os envolvidos.
4. Registre o combinado.

## Entradas
- Tarefas do projeto
- Versões

## Saídas
- Registro de coordenação

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não decide questão técnica de disciplina

## Critérios de qualidade
- Todas as disciplinas citam a mesma versão

## Exemplo
Estrutura usava planta v2 enquanto a aprovada é v3: tarefa reaberta.

## Referências técnicas
- Nenhuma referência normativa específica.
