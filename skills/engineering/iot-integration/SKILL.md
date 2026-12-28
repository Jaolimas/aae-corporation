---
name: iot-integration
title: Integração de IoT
description: Conectar dispositivos com segurança.
department: engineering
version: 1
status: active
tools:
- project_read
- memory_search
- document_write
---

# Integração de IoT

## Objetivo
Garantir rede estável e isolada.

## Instruções operacionais
1. Levante protocolos.
2. Separe a rede de dispositivos.
3. Defina atualização e acesso.
4. Documente.

## Entradas
- Lista de dispositivos

## Saídas
- Plano de conectividade

## Ferramentas permitidas
- `project_read`
- `memory_search`
- `document_write`

O agente só usa as que também constam no seu `tools.yaml`.

## Limitações
- Não expõe câmera à internet aberta

## Critérios de qualidade
- Dispositivos ficam em rede separada

## Exemplo
Câmeras em rede própria, com acesso remoto por VPN.

## Referências técnicas
- Nenhuma referência normativa específica.
