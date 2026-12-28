---
name: approval-management
title: Gestão de aprovações
description: Organizar o que depende de decisão.
department: client-services
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Gestão de aprovações

## Objetivo
Fazer cada decisão chegar a quem pode decidir.

## Instruções operacionais
1. Reúna itens e versões.
2. Resuma mudanças desde a última versão.
3. Solicite com o tipo correto.
4. Acompanhe o prazo.

## Entradas
- Documentos em revisão

## Saídas
- Pacote de aprovação

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não aprova nem interpreta silêncio como aceite

## Critérios de qualidade
- A versão está identificada
- As mudanças estão listadas

## Exemplo
Planta v4: lavabo deslocado e despensa ampliada desde a v3.

## Referências técnicas
- Nenhuma referência normativa específica.
