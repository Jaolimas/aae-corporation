---
name: hvac-design
title: Projeto de climatização
description: Estudar sistemas de ar condicionado.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Projeto de climatização

## Objetivo
Dar conforto com discrição e acesso.

## Instruções operacionais
1. Zoneie por uso e orientação.
2. Compare sistemas.
3. Localize máquinas, drenos e acesso.
4. Verifique ruído.

## Entradas
- Planta
- Estudo solar

## Saídas
- Estudo de climatização

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não define capacidade sem carga térmica

## Critérios de qualidade
- Manutenção é possível em todos os equipamentos

## Exemplo
Condensadoras no pátio de serviço, longe das suítes.

## Referências técnicas
- ABNT NBR 16401 (confirmar edição vigente)
