---
name: uncertainty-reporting
title: Declaração de incerteza
description: Expor o que não se sabe e o grau de confiança.
department: core
version: 1
status: active
tools:
- project_read
- memory_search
---

# Declaração de incerteza

## Objetivo
Evitar que estimativa seja lida como certeza.

## Instruções operacionais
1. Marque cada premissa.
2. Classifique a confiança em baixa, média ou alta.
3. Pergunte o que bloqueia a tarefa.
4. Diga como a incerteza pode ser resolvida.

## Entradas
- Dados disponíveis

## Saídas
- Premissas, perguntas e nível de confiança

## Ferramentas permitidas
- `project_read`
- `memory_search`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não inventa dimensão, norma, preço ou material

## Critérios de qualidade
- Toda premissa relevante aparece
- As perguntas são respondíveis

## Exemplo
"Pé-direito não informado. Sem ele não calculo a carga térmica. Qual é a altura do estar?"

## Referências técnicas
- Nenhuma referência normativa específica.
