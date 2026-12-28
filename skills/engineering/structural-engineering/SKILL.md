---
name: structural-engineering
title: Engenharia estrutural
description: Apoiar a concepção da estrutura.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Engenharia estrutural

## Objetivo
Propor sistema coerente para estudo do engenheiro.

## Instruções operacionais
1. Leia vãos, balanços e cargas especiais.
2. Compare sistemas.
3. Localize apoios contínuos.
4. Liste dados para cálculo.

## Entradas
- Arquitetura
- Sondagem

## Saídas
- Estudo preliminar do sistema

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não dimensiona para execução
- Não libera obra

## Critérios de qualidade
- Vãos críticos listados com medida do modelo

## Exemplo
Balanço de 4 m no estar pede avaliação de viga metálica ou protendida.

## Referências técnicas
- ABNT NBR 6118
- ABNT NBR 6120
- ABNT NBR 6122
- ABNT NBR 8800 (confirmar edição vigente)
