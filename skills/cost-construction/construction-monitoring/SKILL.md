---
name: construction-monitoring
title: Acompanhamento de obra
description: Acompanhar a execução informada.
department: cost-construction
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Acompanhamento de obra

## Objetivo
Perceber desvio cedo.

## Instruções operacionais
1. Receba medições e fotos.
2. Compare com o plano.
3. Registre desvio e causa.
4. Alerte.

## Entradas
- Relatos
- Cronograma

## Saídas
- Relatório de acompanhamento

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não atesta execução sem vistoria

## Critérios de qualidade
- Dado informado é diferente de verificado

## Exemplo
Alvenaria em 60%, previsto 75%, segundo a construtora.

## Referências técnicas
- Nenhuma referência normativa específica.
