---
name: building-systems
title: Sistemas prediais
description: Coordenar gás, segurança, energia e especiais.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Sistemas prediais

## Objetivo
Integrar sistemas complementares.

## Instruções operacionais
1. Liste sistemas do projeto.
2. Defina espaço técnico.
3. Verifique acesso e ventilação.
4. Compatibilize.

## Entradas
- Programa
- Disciplinas

## Saídas
- Mapa de sistemas

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não projeta gás ou incêndio para execução

## Critérios de qualidade
- Todo sistema tem espaço e acesso

## Exemplo
Gerador exige exaustão e distância dos dormitórios.

## Referências técnicas
- ABNT NBR 13103 (confirmar edição vigente)
