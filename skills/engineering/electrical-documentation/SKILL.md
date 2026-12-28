---
name: electrical-documentation
title: Documentação elétrica
description: Organizar documentos de elétrica.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Documentação elétrica

## Objetivo
Deixar o projeto pronto para validação.

## Instruções operacionais
1. Reúna plantas, quadros e diagramas.
2. Confira identificação de circuitos.
3. Cruze com arquitetura.
4. Liste faltas.

## Entradas
- Estudo elétrico

## Saídas
- Conjunto documental preliminar

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não substitui ART

## Critérios de qualidade
- Circuitos iguais em planta e quadro

## Exemplo
Circuito 12 está no quadro e não aparece em planta.

## Referências técnicas
- ABNT NBR 5410
- ABNT NBR 5419 (confirmar edição vigente)
