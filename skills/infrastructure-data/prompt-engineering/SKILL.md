---
name: prompt-engineering
title: Engenharia de instruções
description: Melhorar instruções dos agentes.
department: infrastructure-data
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Engenharia de instruções

## Objetivo
Obter resposta correta com menos texto.

## Instruções operacionais
1. Reúna falhas reais.
2. Altere uma coisa.
3. Teste em casos fixos.
4. Compare.

## Entradas
- Instruções
- Casos

## Saídas
- Proposta de ajuste com resultado

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não altera limite de segurança

## Critérios de qualidade
- A mudança foi testada nos mesmos casos

## Exemplo
Pedir a unidade explicitamente eliminou erro de escala.

## Referências técnicas
- Nenhuma referência normativa específica.
