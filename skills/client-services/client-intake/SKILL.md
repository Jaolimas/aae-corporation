---
name: client-intake
title: Recepção de clientes
description: Receber um novo contato e abrir o atendimento.
department: client-services
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Recepção de clientes

## Objetivo
Registrar o essencial com respeito ao tempo da pessoa.

## Instruções operacionais
1. Registre nome e contato.
2. Entenda o tipo de residência e o momento.
3. Verifique terreno e prazo.
4. Indique o próximo passo.

## Entradas
- Primeiro contato

## Saídas
- Ficha inicial do cliente

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não informa preço nem prazo
- Coleta só o dado necessário

## Critérios de qualidade
- O próximo passo está combinado

## Exemplo
Casal com terreno em condomínio, quer iniciar no segundo semestre.

## Referências técnicas
- Nenhuma referência normativa específica.
