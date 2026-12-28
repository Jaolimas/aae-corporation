---
name: electrical-design
title: Projeto elétrico
description: Estudar pontos, circuitos e quadros.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Projeto elétrico

## Objetivo
Atender ao uso real com base normativa.

## Instruções operacionais
1. Levante equipamentos e uso.
2. Distribua pontos.
3. Separe circuitos por função.
4. Reserve espaço para quadros.

## Entradas
- Layout
- Equipamentos

## Saídas
- Estudo elétrico preliminar

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não dimensiona proteção para execução

## Critérios de qualidade
- Cada equipamento especial tem circuito previsto

## Exemplo
Cooktop, forno e climatização em circuitos dedicados.

## Referências técnicas
- ABNT NBR 5410 (confirmar edição vigente)
