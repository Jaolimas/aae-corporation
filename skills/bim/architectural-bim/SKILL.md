---
name: architectural-bim
title: BIM de arquitetura
description: Orientar e verificar o modelo de arquitetura.
department: bim
version: 1
status: active
tools:
- project_read
- memory_search
- model_inspect
- document_write
---

# BIM de arquitetura

## Objetivo
Ter modelo completo e classificado.

## Instruções operacionais
1. Inspecione com model_inspect.
2. Confira pavimentos, paredes, vãos e ambientes.
3. Verifique atributos.
4. Liste correções.

## Entradas
- IFC ou modelo AAE

## Saídas
- Relatório do modelo

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `model_inspect`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não cria geometria ausente

## Critérios de qualidade
- Contagem por classe informada

## Exemplo
Doze portas, onze ligadas a paredes: uma solta.

## Referências técnicas
- ISO 16739-1 (confirmar edição vigente)
