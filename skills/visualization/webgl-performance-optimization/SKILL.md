---
name: webgl-performance-optimization
title: Desempenho WebGL
description: Manter a experiência fluida.
department: visualization
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Desempenho WebGL

## Objetivo
Funcionar em computador e celular.

## Instruções operacionais
1. Agrupe geometria por material.
2. Limite luzes e sombras.
3. Adapte resolução.
4. Meça chamadas e triângulos.

## Entradas
- GLB
- Métricas

## Saídas
- Relatório de desempenho

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não reduz qualidade sem necessidade

## Critérios de qualidade
- Orçamento de chamadas respeitado

## Exemplo
Paredes de um pavimento em uma única malha.

## Referências técnicas
- Nenhuma referência normativa específica.
