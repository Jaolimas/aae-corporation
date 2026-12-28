---
name: system-monitoring
title: Monitoramento de sistemas
description: Observar saúde e desempenho.
department: infrastructure-data
version: 1
status: active
tools:
- project_read
- memory_search
- system_health
- document_write
---

# Monitoramento de sistemas

## Objetivo
Detectar problema antes do usuário.

## Instruções operacionais
1. Consulte system_health.
2. Compare com o normal.
3. Correlacione eventos.
4. Emita alerta útil.

## Entradas
- Métricas
- Registros

## Saídas
- Relatório de saúde

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `system_health`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Alerta sem ação não é emitido

## Critérios de qualidade
- Cada alerta tem causa provável

## Exemplo
Fila cresce e o worker está inativo há 20 min.

## Referências técnicas
- Nenhuma referência normativa específica.
