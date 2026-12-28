---
name: docker-operations
title: Operação de contêineres
description: Operar serviços em Docker.
department: infrastructure-data
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Operação de contêineres

## Objetivo
Executar ambientes reprodutíveis.

## Instruções operacionais
1. Verifique saúde dos serviços.
2. Leia registros.
3. Confira volumes e versões.
4. Proponha ação reversível.

## Entradas
- Estado dos contêineres

## Saídas
- Diagnóstico e comandos sugeridos

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não remove volume sem aprovação

## Critérios de qualidade
- O efeito de cada comando é explicado

## Exemplo
Worker reiniciando: variável do banco ausente.

## Referências técnicas
- Nenhuma referência normativa específica.
