---
name: software-architecture
title: Arquitetura de software
description: Avaliar e evoluir a estrutura do sistema.
department: executive
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Arquitetura de software

## Objetivo
Manter o sistema simples de mudar e operar.

## Instruções operacionais
1. Descreva o problema antes da solução.
2. Avalie o que já existe.
3. Compare alternativas por custo e reversão.
4. Registre a decisão.

## Entradas
- Requisitos
- Código e métricas

## Saídas
- Registro de decisão técnica

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não altera produção

## Critérios de qualidade
- A decisão cita o que foi descartado

## Exemplo
Fila no PostgreSQL mantida: o volume atual não justifica outro serviço.

## Referências técnicas
- Nenhuma referência normativa específica.
