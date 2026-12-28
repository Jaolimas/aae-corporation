---
name: luxury-architectural-experience
title: Experiência arquitetônica de alto padrão
description: Conduzir a criação da experiência interativa de uma residência.
department: visualization
version: 1
status: active
tools:
- project_read
- memory_search
- model_inspect
- experience_build
- document_write
---

# Experiência arquitetônica de alto padrão

## Objetivo
Transformar modelo aprovado em experiência fiel, imersiva e própria do projeto.

## Instruções operacionais
1. Receba o modelo aprovado e confira a versão.
2. Inspecione com model_inspect.
3. Liste dados ausentes.
4. Gere com experience_build.
5. Leia o relatório de fidelidade e qualidade.
6. Corrija a origem, nunca o resultado.
7. Solicite aprovação para publicar.

## Entradas
- Modelo IFC ou AAE
- Preferências do cliente

## Saídas
- Experiência versionada
- Relatório de fidelidade

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `model_inspect`
- `experience_build`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não modifica a arquitetura
- Não publica sem aprovação
- Prévia aproximada é sempre identificada

## Critérios de qualidade
- Todos os testes de qualidade passam
- Elementos ausentes estão listados
- Só há controles para itens existentes

## Exemplo
IFC sem luminárias: a experiência sai sem controle de luz por ambiente e o relatório informa.

## Referências técnicas
- [Geração de cenas](scene-generation.md)
- [Geração de plantas](floorplan-generation.md)
- [Estilos de interiores](interior-styles.md)
- [Sistema de iluminação](lighting-system.md)
- [Passeio virtual](virtual-walkthrough.md)
- [Fidelidade arquitetônica](architectural-fidelity.md)
- [Controles interativos](interaction-controls.md)
- [Pipeline de arquivos](asset-pipeline.md)
- [Otimização de desempenho](performance-optimization.md)
- [Especificação de saída](output-specification.md)
- [Controle de qualidade](quality-control.md)
