---
name: interactive-3d-architecture
title: Arquitetura 3D interativa
description: Definir o modelo 3D navegável.
department: visualization
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
- model_inspect
---

# Arquitetura 3D interativa

## Objetivo
Permitir entender a casa por fora e por dentro.

## Instruções operacionais
1. Use a geometria gerada da origem.
2. Ofereça vista isométrica e órbita.
3. Permita isolar pavimento e ocultar cobertura.
4. Ligue seleção ao painel.

## Entradas
- Scene.json
- GLB

## Saídas
- Requisitos e verificação do modelo 3D

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`
- `model_inspect`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não simplifica a ponto de mudar forma

## Critérios de qualidade
- Seleção no 3D e na planta coincidem

## Exemplo
Selecionar a suíte destaca o piso e abre área e medidas.

## Referências técnicas
- Nenhuma referência normativa específica.
