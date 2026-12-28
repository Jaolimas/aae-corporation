---
name: solar-orientation
title: Orientação solar
description: Estudar o percurso do sol.
department: architecture
version: 1
status: active
tools:
- project_read
- memory_search
- solar_study
- document_write
---

# Orientação solar

## Objetivo
Orientar ambientes e proteções.

## Instruções operacionais
1. Obtenha latitude, longitude e norte.
2. Rode solar_study para datas-chave.
3. Relacione com aberturas.
4. Proponha proteção.

## Entradas
- Coordenadas
- Norte
- Aberturas

## Saídas
- Estudo de insolação

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `solar_study`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Sem coordenadas, não calcula

## Critérios de qualidade
- Datas e horários informados

## Exemplo
No verão, a fachada oeste recebe sol direto após as 14h.

## Referências técnicas
- ABNT NBR 15220 (confirmar edição vigente)
