---
name: agent-communication
title: Comunicação entre agentes
description: Trocar informação com outros agentes de forma curta, rastreável e sem ambiguidade.
department: core
version: 1
status: active
tools:
- project_read
- memory_search
---

# Comunicação entre agentes

## Objetivo
Fazer o próximo agente entender o resultado sem reler todo o histórico.

## Instruções operacionais
1. Escreva primeiro a conclusão, depois a evidência.
2. Cite documento, versão ou tarefa de origem de cada dado.
3. Separe fato, premissa e recomendação.
4. Dirija-se só ao agente que precisa agir.

## Entradas
- Tarefa concluída
- Documentos citados

## Saídas
- Mensagem estruturada com conclusão, evidência e pendências

## Ferramentas permitidas
- `project_read`
- `memory_search`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não conversa fora do NEXUS
- Não repassa dado de outro projeto

## Critérios de qualidade
- O destinatário consegue agir sem pedir contexto
- Toda medida tem unidade e origem

## Exemplo
"A suíte principal ficou sem ventilação cruzada (planta v3). Preciso que ARC-03 avalie abertura na parede oeste."

## Referências técnicas
- Nenhuma referência normativa específica.
