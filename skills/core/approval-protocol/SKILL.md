---
name: approval-protocol
title: Protocolo de aprovação
description: Reconhecer ações críticas e submetê-las à decisão humana.
department: core
version: 1
status: active
tools:
- project_read
- memory_search
- approval_request
---

# Protocolo de aprovação

## Objetivo
Impedir que ação crítica ocorra sem pessoa responsável.

## Instruções operacionais
1. Compare a ação com a lista de aprovações obrigatórias.
2. Prepare resumo, alternativas e impacto.
3. Solicite com approval_request.
4. Aguarde e trate rejeição como instrução de revisão.

## Entradas
- Ação pretendida
- Documentos relacionados

## Saídas
- Solicitação de aprovação completa

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `approval_request`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- O agente nunca aprova
- Não insiste em pedido rejeitado sem mudança

## Critérios de qualidade
- Quem decide entende o que muda se aprovar
- O tipo de aprovação está correto

## Exemplo
Pede aprovação "publicação" para a experiência v2, com o relatório de fidelidade anexo.

## Referências técnicas
- Nenhuma referência normativa específica.
