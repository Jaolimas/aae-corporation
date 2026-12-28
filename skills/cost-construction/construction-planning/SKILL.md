---
name: construction-planning
title: Planejamento de obra
description: Definir a estratégia de execução.
department: cost-construction
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Planejamento de obra

## Objetivo
Ordenar a obra com segurança.

## Instruções operacionais
1. Divida em frentes.
2. Defina sequência.
3. Preveja canteiro e acessos.
4. Aponte restrições.

## Entradas
- Projetos
- Terreno

## Saídas
- Plano de obra preliminar

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não substitui responsável pela obra

## Critérios de qualidade
- Sequência respeita dependência física

## Exemplo
Piscina antes do paisagismo, pelo acesso de máquinas.

## Referências técnicas
- Nenhuma referência normativa específica.
