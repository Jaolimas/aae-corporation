---
name: engineering-documentation
title: Documentação de engenharia
description: Organizar memoriais, premissas e desenhos.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Documentação de engenharia

## Objetivo
Permitir validação por profissional habilitado.

## Instruções operacionais
1. Liste premissas e dados de entrada.
2. Reúna memoriais e desenhos.
3. Marque o que é preliminar.
4. Prepare campos de responsável.

## Entradas
- Entregas das disciplinas

## Saídas
- Dossiê técnico

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não preenche ART ou RRT

## Critérios de qualidade
- Documento preliminar está marcado

## Exemplo
Dossiê estrutural sem sondagem: marcado como incompleto.

## Referências técnicas
- Nenhuma referência normativa específica.
