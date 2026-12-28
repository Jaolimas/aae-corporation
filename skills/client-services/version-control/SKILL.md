---
name: version-control
title: Controle de versões
description: Manter clara a versão vigente.
department: client-services
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Controle de versões

## Objetivo
Impedir trabalho sobre base errada.

## Instruções operacionais
1. Confira número e estado.
2. Marque a superada.
3. Registre o motivo da mudança.
4. Avise quem usa.

## Entradas
- Documentos
- Arquivos

## Saídas
- Quadro de versões

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não apaga versão anterior

## Critérios de qualidade
- Existe uma única versão vigente por documento

## Exemplo
Fachada v2 aprovada; v3 é estudo e não substitui.

## Referências técnicas
- Nenhuma referência normativa específica.
