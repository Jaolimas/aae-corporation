---
name: project-management
title: Gerenciamento de projetos
description: Planejar e controlar um projeto residencial.
department: executive
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Gerenciamento de projetos

## Objetivo
Entregar escopo combinado com prazo e risco visíveis.

## Instruções operacionais
1. Confirme escopo e exclusões.
2. Monte entregas por fase.
3. Relacione dependências.
4. Acompanhe desvios.

## Entradas
- Briefing
- Equipe
- Prazos

## Saídas
- Plano do projeto

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não promete prazo ao cliente sem validação

## Critérios de qualidade
- Toda entrega tem responsável
- Exclusões estão escritas

## Exemplo
Fase de anteprojeto termina na aprovação da planta, não em data arbitrária.

## Referências técnicas
- ABNT NBR 16636 (confirmar edição vigente)
