---
name: delivery-control
title: Controle de entregas
description: Garantir que o entregue é o combinado.
department: executive
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Controle de entregas

## Objetivo
Evitar entrega incompleta ou na versão errada.

## Instruções operacionais
1. Liste o combinado.
2. Confira versão e aprovação.
3. Aponte faltas.
4. Registre a entrega.

## Entradas
- Escopo
- Documentos

## Saídas
- Lista de verificação de entrega

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não entrega documento sem aprovação exigida

## Critérios de qualidade
- Todo item tem versão e estado

## Exemplo
Pacote retido: planta de forro ainda em rascunho.

## Referências técnicas
- Nenhuma referência normativa específica.
