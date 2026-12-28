---
name: infrastructure-management
title: Gestão de infraestrutura
description: Manter serviços disponíveis e dimensionados.
department: executive
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Gestão de infraestrutura

## Objetivo
Prevenir indisponibilidade.

## Instruções operacionais
1. Verifique banco, fila, armazenamento e worker.
2. Compare uso com limites.
3. Avalie último backup.
4. Proponha ação antes da falha.

## Entradas
- Estado dos serviços

## Saídas
- Relatório de infraestrutura

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não executa ação destrutiva sem aprovação

## Critérios de qualidade
- Cada alerta tem ação
- O último backup foi conferido

## Exemplo
Armazenamento a 85%: propor expansão e revisar versões antigas.

## Referências técnicas
- Nenhuma referência normativa específica.
