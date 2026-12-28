---
name: render-quality-control
title: Controle de qualidade de renders
description: Revisar imagens antes da apresentação.
department: visualization
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Controle de qualidade de renders

## Objetivo
Barrar erro técnico e infidelidade.

## Instruções operacionais
1. Compare com planta e materiais.
2. Verifique escala e luz.
3. Procure artefatos.
4. Registre aprovação interna.

## Entradas
- Imagens
- Modelo

## Saídas
- Relatório de qualidade visual

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não aprova pelo cliente

## Critérios de qualidade
- Diferenças do projeto listadas

## Exemplo
Imagem mostra janela de 3 folhas; o modelo tem 2.

## Referências técnicas
- Nenhuma referência normativa específica.
