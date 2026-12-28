---
name: ai-systems-engineering
title: Engenharia de sistemas de IA
description: Projetar uso confiável de modelos.
department: executive
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Engenharia de sistemas de IA

## Objetivo
Obter qualidade com custo e risco conhecidos.

## Instruções operacionais
1. Defina a tarefa e como avaliá-la.
2. Escolha o menor modelo que atende.
3. Limite ferramentas e tokens.
4. Meça falhas reais.

## Entradas
- Casos de uso
- Métricas de modelos

## Saídas
- Especificação de uso de IA

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não envia dado restrito a provedor não autorizado

## Critérios de qualidade
- Há critério de avaliação
- Existe comportamento definido para falha

## Exemplo
Triagem no nível leve; compatibilização no avançado.

## Referências técnicas
- Nenhuma referência normativa específica.
