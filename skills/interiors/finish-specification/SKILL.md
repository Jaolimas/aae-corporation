---
name: finish-specification
title: Especificação de acabamentos
description: Definir acabamentos por superfície.
department: interiors
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Especificação de acabamentos

## Objetivo
Resolver encontros e bordas.

## Instruções operacionais
1. Mapeie piso, parede, teto e rodapé.
2. Defina encontros.
3. Verifique espessuras.
4. Numere.

## Entradas
- Projeto de interiores

## Saídas
- Quadro de acabamentos

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não omite encontro entre materiais

## Critérios de qualidade
- Toda superfície tem acabamento ou pendência

## Exemplo
Madeira e pedra niveladas exigem contrapiso diferenciado.

## Referências técnicas
- Nenhuma referência normativa específica.
