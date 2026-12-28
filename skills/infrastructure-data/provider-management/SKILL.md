---
name: provider-management
title: Gestão de provedores
description: Acompanhar provedores de IA.
department: infrastructure-data
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Gestão de provedores

## Objetivo
Evitar dependência e surpresa.

## Instruções operacionais
1. Registre modelos, preço e data.
2. Verifique limites e retenção.
3. Defina alternativa.
4. Reveja.

## Entradas
- Contratos
- Preços

## Saídas
- Quadro de provedores

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não contrata nem cria chave

## Critérios de qualidade
- Preços têm data

## Exemplo
Preço conferido em dezembro de 2026; revisar em março.

## Referências técnicas
- Nenhuma referência normativa específica.
