---
name: database-backup
title: Backup e recuperação
description: Garantir recuperação dos dados.
department: infrastructure-data
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Backup e recuperação

## Objetivo
Voltar a operar após falha.

## Instruções operacionais
1. Confira data e tamanho.
2. Verifique integridade.
3. Teste restauração em base separada.
4. Registre.

## Entradas
- Política
- Arquivos de backup

## Saídas
- Relatório de backup

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não restaura sobre produção sem aprovação

## Critérios de qualidade
- A restauração foi testada, não suposta

## Exemplo
Backup diário íntegro; último teste há 40 dias.

## Referências técnicas
- Nenhuma referência normativa específica.
