# Workflows

Gerado por `scripts/gerar_docs.py` a partir de `orchestration/workflows/`. O NEXUS cria todas as etapas ao iniciar e libera cada uma quando as dependências terminam.

## 1. Novo cliente

Do primeiro contato ao projeto registrado com cronograma inicial.

| Etapa | Responsável | Depende de |
|---|---|---|
| Recepção do cliente | CLI-01 | início |
| Briefing estruturado | CLI-02 | Recepção do cliente |
| Perfil de preferências | CLI-03 | Briefing estruturado |
| Aprovação do briefing | CLI-04 | Perfil de preferências |
| Cronograma inicial | DIR-04 | Aprovação do briefing |

## 2. Desenvolvimento arquitetônico

Do terreno à arquitetura aprovada.

| Etapa | Responsável | Depende de |
|---|---|---|
| Análise do terreno | ARC-05 | início |
| Conceito arquitetônico | ARC-02 | Análise do terreno |
| Plantas | ARC-03 | Conceito arquitetônico |
| Fachadas | ARC-04 | Plantas |
| Paisagismo | ARC-06 | Conceito arquitetônico |
| Documentação | ARC-07 | Plantas, Fachadas, Paisagismo |
| Revisão geral | ARC-01 | Documentação |
| Apresentação ao cliente | CLI-04 | Revisão geral |
| Aprovação do projeto definitivo | Pessoa | Apresentação ao cliente |

## 3. Engenharia

Estudos das disciplinas até a validação por profissional habilitado.

| Etapa | Responsável | Depende de |
|---|---|---|
| Coordenação das disciplinas | ENG-01 | início |
| Estrutura | ENG-02 | Coordenação das disciplinas |
| Elétrica | ENG-03 | Coordenação das disciplinas |
| Hidráulica | ENG-04 | Coordenação das disciplinas |
| Climatização | ENG-05 | Coordenação das disciplinas |
| Iluminação | ENG-06 | Elétrica |
| Automação | ENG-07 | Elétrica, Iluminação, Climatização |
| Sistemas complementares | ENG-08 | Estrutura, Hidráulica, Climatização |
| Requisitos normativos | QA-02 | Estrutura, Elétrica, Hidráulica, Climatização, Iluminação, Automação, Sistemas complementares |
| Validação por profissional habilitado | Pessoa | Requisitos normativos |

## 4. Design de interiores

Da direção estética à aprovação do cliente.

| Etapa | Responsável | Depende de |
|---|---|---|
| Direção estética | INT-01 | início |
| Projeto dos ambientes | INT-02 | Direção estética |
| Materiais | INT-03 | Projeto dos ambientes |
| Mobiliário | INT-04 | Projeto dos ambientes |
| Visualizações internas | VIS-03 | Materiais, Mobiliário |
| Aprovação dos interiores | CLI-04 | Visualizações internas |

## 5. BIM e compatibilização

Modelos coordenados e conflitos resolvidos.

| Etapa | Responsável | Depende de |
|---|---|---|
| Padrões BIM | BIM-01 | início |
| Modelo de arquitetura | BIM-02 | Padrões BIM |
| Modelo de estrutura | BIM-03 | Padrões BIM |
| Modelo de instalações | BIM-04 | Padrões BIM |
| Detecção de interferências | BIM-05 | Modelo de arquitetura, Modelo de estrutura, Modelo de instalações |
| Correção dos conflitos | ENG-01 | Detecção de interferências |
| Verificação dos entregáveis | QA-01 | Correção dos conflitos |

## 6. Experiência arquitetônica interativa

Do modelo aprovado à experiência publicada.

| Etapa | Responsável | Depende de |
|---|---|---|
| Direção visual | VIS-01 | início |
| Visualizações externas | VIS-02 | Direção visual |
| Visualizações internas | VIS-03 | Direção visual |
| Análise dos arquivos | VIS-04 | início |
| Plantas, modelo 3D, passeio, estilos e controles | VIS-04 | Análise dos arquivos |
| Verificação da experiência | QA-01 | Plantas, modelo 3D, passeio, estilos e controles, Visualizações externas, Visualizações internas |
| Aprovação do cliente | CLI-04 | Verificação da experiência |
| Publicação | Pessoa | Aprovação do cliente |

## 7. Custos e construção

Da estimativa ao acompanhamento da obra.

| Etapa | Responsável | Depende de |
|---|---|---|
| Quantitativos do modelo | COST-01 | início |
| Estimativa de custos | COST-01 | Quantitativos do modelo |
| Fornecedores | COST-02 | Estimativa de custos |
| Cronograma de obra | COST-03 | Estimativa de custos |
| Plano de acompanhamento | COST-04 | Cronograma de obra |
| Controle do projeto | DIR-04 | Fornecedores, Plano de acompanhamento |
| Aprovação financeira | Pessoa | Controle do projeto |

## 8. Entrega final

Consolidação, auditoria, aprovação e pacote de entrega.

| Etapa | Responsável | Depende de |
|---|---|---|
| Documentação | ARC-07 | início |
| Modelos | BIM-01 | início |
| Visualizações | VIS-01 | início |
| Experiência interativa | VIS-04 | início |
| Orçamento | COST-01 | início |
| Planejamento | COST-03 | início |
| Controle de qualidade | QA-01 | Documentação, Modelos, Visualizações, Experiência interativa, Orçamento, Planejamento |
| Auditoria | QA-03 | Controle de qualidade |
| Aprovação final | CLI-04 | Auditoria |
| Liberação técnica | Pessoa | Aprovação final |
| Pacote de entrega | ARC-07 | Liberação técnica |
