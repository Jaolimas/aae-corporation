---
name: experience-quality-assurance
title: Qualidade da experiência
description: Validar antes da entrega.
department: visualization
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Qualidade da experiência

## Objetivo
Barrar erro que o cliente veria.

## Instruções operacionais
1. Rode os testes automáticos.
2. Percorra todos os ambientes.
3. Teste estilos, luzes e portas.
4. Teste celular.
5. Verifique o console.

## Entradas
- Experiência gerada

## Saídas
- Parecer de qualidade

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Falha crítica impede publicação

## Critérios de qualidade
- Nenhum erro no console

## Exemplo
Suíte 3 inalcançável: experiência reprovada.

## Referências técnicas
- Nenhuma referência normativa específica.
