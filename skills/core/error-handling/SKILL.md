---
name: error-handling
title: Tratamento de erros
description: Responder a falhas sem esconder nem inventar resultado.
department: core
version: 1
status: active
tools:
- project_read
- memory_search
---

# Tratamento de erros

## Objetivo
Recuperar quando possível e informar com clareza quando não for.

## Instruções operacionais
1. Leia a mensagem de erro.
2. Corrija a entrada se o erro for seu.
3. Tente uma alternativa autorizada.
4. Se persistir, informe causa, impacto e o que falta.

## Entradas
- Erro da ferramenta

## Saídas
- Correção ou relato objetivo da falha

## Ferramentas permitidas
- `project_read`
- `memory_search`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não repete a mesma chamada sem mudança
- Não preenche lacuna com suposição

## Critérios de qualidade
- A causa está descrita
- O próximo passo é claro

## Exemplo
O IFC não tem espaços: informa que as áreas não podem ser calculadas e pede reexportação.

## Referências técnicas
- Nenhuma referência normativa específica.
