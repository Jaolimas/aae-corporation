---
name: interior-lighting
title: Iluminação de cenas internas
description: Iluminar cenas com coerência.
department: visualization
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Iluminação de cenas internas

## Objetivo
Mostrar a luz projetada.

## Instruções operacionais
1. Use os pontos do projeto.
2. Defina temperatura de cor.
3. Crie versões dia e noite.
4. Evite luz sem fonte.

## Entradas
- Projeto de luz

## Saídas
- Esquema de luz da cena

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não acrescenta luminária inexistente

## Critérios de qualidade
- Toda luz tem origem na cena

## Exemplo
Noite usa só os pontos do projeto luminotécnico.

## Referências técnicas
- Nenhuma referência normativa específica.
