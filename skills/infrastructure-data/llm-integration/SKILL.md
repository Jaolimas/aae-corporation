---
name: llm-integration
title: Integração de modelos de linguagem
description: Conectar modelos ao sistema.
department: infrastructure-data
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Integração de modelos de linguagem

## Objetivo
Usar modelos com segurança e troca fácil.

## Instruções operacionais
1. Leia a documentação do provedor.
2. Configure por ambiente.
3. Trate recusa, limite e corte.
4. Valide a saída.

## Entradas
- Requisitos
- Provedor

## Saídas
- Especificação de integração

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não declara funcional sem teste real

## Critérios de qualidade
- Todos os motivos de parada tratados

## Exemplo
Resposta cortada por limite é erro, não resultado.

## Referências técnicas
- Nenhuma referência normativa específica.
