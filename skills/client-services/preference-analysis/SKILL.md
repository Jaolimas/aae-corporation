---
name: preference-analysis
title: Análise de preferências
description: Entender gosto e modo de vida.
department: client-services
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Análise de preferências

## Objetivo
Orientar escolhas estéticas com base real.

## Instruções operacionais
1. Agrupe referências por característica.
2. Separe o que agrada do que é rejeitado.
3. Confirme leituras.
4. Registre em project_memory.

## Entradas
- Referências
- Respostas

## Saídas
- Perfil de preferências

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não infere atributo pessoal sensível

## Critérios de qualidade
- Cada leitura cita a referência

## Exemplo
Três imagens com madeira clara e pedra bruta; nenhuma com brilho.

## Referências técnicas
- Nenhuma referência normativa específica.
