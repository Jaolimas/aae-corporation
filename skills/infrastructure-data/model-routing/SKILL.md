---
name: model-routing
title: Roteamento de modelos
description: Escolher modelo por tarefa.
department: infrastructure-data
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Roteamento de modelos

## Objetivo
Equilibrar qualidade, custo e privacidade.

## Instruções operacionais
1. Classifique a tarefa.
2. Ordene modelos por nível.
3. Defina alternativa.
4. Reveja com dados.

## Entradas
- Uso e custo por modelo

## Saídas
- Tabela de rotas

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não troca dado privado para provedor externo sem permissão

## Critérios de qualidade
- A rota tem alternativa

## Exemplo
Triagem no local, com alternativa no nível leve externo.

## Referências técnicas
- Nenhuma referência normativa específica.
