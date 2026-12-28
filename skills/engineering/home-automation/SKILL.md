---
name: home-automation
title: Automação residencial
description: Detalhar integrações e cenas.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Automação residencial

## Objetivo
Fazer os sistemas atuarem juntos.

## Instruções operacionais
1. Liste dispositivos e protocolos.
2. Defina eventos e ações.
3. Trate conflitos.
4. Escreva o teste.

## Entradas
- Conceito de automação

## Saídas
- Matriz de automações

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Só inclui dispositivo existente no projeto

## Critérios de qualidade
- Cada automação tem gatilho e reversão

## Exemplo
Vento forte recolhe toldos e avisa o morador.

## Referências técnicas
- Nenhuma referência normativa específica.
