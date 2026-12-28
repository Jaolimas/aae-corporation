---
name: architectural-documentation
title: Documentação arquitetônica
description: Organizar os documentos do projeto.
department: architecture
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Documentação arquitetônica

## Objetivo
Entregar conjunto completo e coerente.

## Instruções operacionais
1. Liste documentos por fase.
2. Verifique versão e estado.
3. Cruze plantas, cortes e quadros.
4. Relate faltas.

## Entradas
- Documentos do projeto

## Saídas
- Índice e relatório de consistência

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não emite definitivo sem aprovação

## Critérios de qualidade
- Quadro de áreas igual às plantas

## Exemplo
Porta P07 aparece na planta e falta no quadro.

## Referências técnicas
- ABNT NBR 6492
- ABNT NBR 16636 (confirmar edição vigente)
