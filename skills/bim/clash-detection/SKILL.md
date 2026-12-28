---
name: clash-detection
title: Detecção de interferências
description: Localizar conflitos geométricos.
department: bim
version: 1
status: active
tools:
- project_read
- memory_search
- model_clash
- document_write
---

# Detecção de interferências

## Objetivo
Resolver no modelo, não na obra.

## Instruções operacionais
1. Rode model_clash com tolerância declarada.
2. Descarte contatos previstos.
3. Classifique gravidade.
4. Atribua correção.

## Entradas
- Modelo com geometria

## Saídas
- Relatório de interferências

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `model_clash`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Resultado depende do que foi modelado

## Critérios de qualidade
- Tolerância e versão informadas

## Exemplo
Duto atravessa viga: gravidade alta, ENG-05 e ENG-02.

## Referências técnicas
- Nenhuma referência normativa específica.
