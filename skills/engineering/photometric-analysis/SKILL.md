---
name: photometric-analysis
title: Análise fotométrica
description: Verificar níveis de iluminação.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Análise fotométrica

## Objetivo
Conferir se a luz atende ao uso.

## Instruções operacionais
1. Reúna curvas fotométricas.
2. Defina plano de trabalho.
3. Calcule ou peça simulação.
4. Compare com referência.

## Entradas
- Arquivos IES
- Ambiente

## Saídas
- Relatório fotométrico

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Sem arquivo IES, só avaliação qualitativa

## Critérios de qualidade
- Método e plano declarados

## Exemplo
Falta IES do pendente: resultado não calculado.

## Referências técnicas
- ABNT NBR ISO/CIE 8995-1 (confirmar edição vigente)
