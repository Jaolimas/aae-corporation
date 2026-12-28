---
name: bim-documentation
title: Documentação BIM
description: Extrair documentos do modelo.
department: bim
version: 1
status: active
tools:
- project_read
- memory_search
- model_quantities
- document_write
---

# Documentação BIM

## Objetivo
Manter desenho igual ao modelo.

## Instruções operacionais
1. Defina vistas e quadros.
2. Gere quantitativos com model_quantities.
3. Confira com o modelo.
4. Registre versão.

## Entradas
- Modelo aprovado

## Saídas
- Quadros e índice de vistas

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `model_quantities`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não corrige desenho fora do modelo

## Critérios de qualidade
- Quadros citam a versão do modelo

## Exemplo
Quadro de esquadrias gerado do IFC v5.

## Referências técnicas
- Nenhuma referência normativa específica.
