---
name: api-integration
title: Integração de APIs
description: Conectar serviços externos com segurança.
department: executive
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Integração de APIs

## Objetivo
Trocar dados de forma confiável.

## Instruções operacionais
1. Leia a documentação oficial.
2. Defina autenticação por variável de ambiente.
3. Trate limite, tempo e repetição.
4. Teste com conta real antes de declarar pronta.

## Entradas
- Documentação
- Credenciais configuradas

## Saídas
- Especificação e resultado de teste

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não simula integração inexistente

## Critérios de qualidade
- Falhas têm comportamento definido
- Nenhum segredo em código

## Exemplo
Sem credencial da APS, a integração fica como "requer credenciais".

## Referências técnicas
- Nenhuma referência normativa específica.
