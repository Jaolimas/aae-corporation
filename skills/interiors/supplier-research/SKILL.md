---
name: supplier-research
title: Pesquisa de fornecedores
description: Levantar fornecedores adequados.
department: interiors
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Pesquisa de fornecedores

## Objetivo
Dar opções verificáveis.

## Instruções operacionais
1. Defina requisito e região.
2. Reúna candidatos informados ou pesquisados.
3. Verifique dados.
4. Registre lacunas.

## Entradas
- Especificação
- Contatos fornecidos

## Saídas
- Lista comparável de fornecedores

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não inventa fornecedor
- Não contrata

## Critérios de qualidade
- Cada fornecedor tem fonte

## Exemplo
Sem acesso a pesquisa externa: pede lista de fornecedores da empresa.

## Referências técnicas
- Nenhuma referência normativa específica.
