# Relatório de entrega

27 de dezembro de 2026.

**Situação.** O programa instala e roda no Windows, e todos os testes passam. Os agentes trabalham com o Claude Code da pessoa: isso foi testado com uma conta real, em tarefas curtas. O uso em servidor, com Docker, está escrito, mas não foi executado.

## 1. O que foi implementado

- **NEXUS:** distribui tarefas, respeita dependências, repete em falha, troca resultados estruturados entre agentes e retoma após queda.
- **Aprovações:** 12 tipos. Só pessoas decidem, com justificativa e registro. A aprovação técnica exige CREA ou CAU cadastrado.
- **Gestão:** clientes, projetos, briefing, arquivos com versão, documentos, cronograma com caminho crítico, orçamento com fonte por item, memória e histórico.
- **VIS-04:** a partir de um modelo IFC, gera planta interativa, modelo 3D, passeio em primeira pessoa, cinco estilos, três horários de luz e relatório de fidelidade. Os materiais são fotografados, a ficha mostra o que reveste cada superfície, o jardim é o mesmo em todas as casas e, com mais de um andar, a pessoa escolhe por onde começa o passeio.
- **Interface:** oito telas em português, na linguagem visual da Apple (Liquid Glass, tema claro e escuro), para computador e celular, com atualização em tempo real.
- **Segurança:** seis perfis, isolamento por projeto, auditoria e chaves só no servidor.
- **Programa para Windows:** instalador, ícone ao lado do relógio, entrada pela conta do Claude Code, atualização por cima, restauração de backup e remoção que preserva os projetos.
- **Operação:** limites de gasto de IA, backup com restauração, registros e painel de saúde.

## 2. Arquivos e módulos

| Pasta | Conteúdo |
|---|---|
| `backend/aae` | API, NEXUS, provedores de IA, VIS-04, segurança, backup |
| `backend/migrations` | Esquema do banco |
| `frontend` | Site em Next.js, experiência 3D e testes de interface |
| `agents` | 47 agentes, 9 arquivos cada |
| `skills` | 176 skills e 11 documentos do VIS-04 |
| `orchestration/workflows` | 8 workflows |
| `infrastructure`, `docker-compose.yml` | Contêineres e proxy HTTPS |
| `tests` | Testes do servidor |
| `installer`, `scripts/empacotar.py` | Instalador do Windows |
| `docs`, `README.md` | Instalação, operação, arquitetura e API |

## 3. Os 47 agentes

- **Direção executiva (4):** DIR-01 Diretor executivo virtual; DIR-02 Diretor de operações; DIR-03 Diretor de tecnologia; DIR-04 Diretor de gerenciamento de projetos.
- **Atendimento e relacionamento (5):** CLI-01 Especialista em recepção de clientes; CLI-02 Especialista em briefing arquitetônico; CLI-03 Especialista em experiência do cliente; CLI-04 Especialista em aprovações; CLI-05 Especialista em suporte ao cliente.
- **Arquitetura (7):** ARC-01 Arquiteto coordenador; ARC-02 Arquiteto residencial; ARC-03 Especialista em plantas baixas; ARC-04 Especialista em fachadas; ARC-05 Especialista em implantação; ARC-06 Arquiteto paisagista; ARC-07 Especialista em documentação arquitetônica.
- **Engenharia (8):** ENG-01 Coordenador de engenharia; ENG-02 Especialista em engenharia estrutural; ENG-03 Especialista em instalações elétricas; ENG-04 Especialista em instalações hidráulicas; ENG-05 Especialista em climatização; ENG-06 Especialista em iluminação técnica; ENG-07 Especialista em automação residencial; ENG-08 Especialista em sistemas prediais.
- **Design de interiores (4):** INT-01 Diretor de interiores; INT-02 Designer de interiores; INT-03 Especialista em materiais premium; INT-04 Especialista em mobiliário.
- **BIM e modelagem (5):** BIM-01 Gerente BIM; BIM-02 Modelador BIM de arquitetura; BIM-03 Modelador BIM estrutural; BIM-04 Modelador BIM de instalações; BIM-05 Especialista em compatibilização.
- **Visualização e experiência (4):** VIS-01 Diretor de visualização arquitetônica; VIS-02 Artista de visualização externa; VIS-03 Artista de visualização interna; VIS-04 Diretor de experiências arquitetônicas interativas.
- **Custos e construção (4):** COST-01 Especialista em orçamento; COST-02 Especialista em compras e fornecedores; COST-03 Especialista em planejamento de obra; COST-04 Especialista em acompanhamento de obra.
- **Qualidade e conformidade (3):** QA-01 Especialista em controle de qualidade; QA-02 Especialista em conformidade normativa; QA-03 Auditor técnico.
- **Infraestrutura e dados (3):** SYS-01 Especialista em infraestrutura; SYS-02 Especialista em banco de dados; SYS-03 Especialista em integração de IA.

## 4. Skills

**176:** visualização 23, arquitetura 23, engenharia 24, direção 20, atendimento 17, BIM 16, interiores 14, custos e obra 11, infraestrutura 11, qualidade 9 e 8 comuns a todos. Lista em [SKILLS.md](SKILLS.md).

## 5. Workflows

Os oito rodaram do início ao fim nos testes, com respostas de IA simuladas por um servidor local de teste.

| Nº | Workflow | Etapas | Decisão humana obrigatória |
|---|---|---|---|
| 1 | Novo cliente | 5 | |
| 2 | Desenvolvimento arquitetônico | 9 | Projeto definitivo |
| 3 | Engenharia | 10 | Validação por profissional habilitado |
| 4 | Design de interiores | 6 | |
| 5 | BIM e compatibilização | 7 | |
| 6 | Experiência arquitetônica interativa | 8 | Publicação |
| 7 | Custos e construção | 7 | Aprovação financeira |
| 8 | Entrega final | 11 | Liberação técnica |

## 6. Integrações

| Integração | Situação |
|---|---|
| PostgreSQL com pgvector | Testada com banco real |
| IFC | Testada com modelos IFC gerados para o teste. Nenhum arquivo de escritório real foi usado |
| GLB e Three.js | Testadas no Chrome |
| WebSocket | Testado entre duas janelas |
| S3 | Testado só com emulador |
| Redis | Testado só com emulador |
| Claude Code | Testado com conta real por assinatura, no programa instalado: escolha do agente e tarefas com ferramentas. Fluxos completos só com respostas simuladas |
| Anthropic por chave de API, API compatível com OpenAI, Ollama | Código pronto. Testado só com servidor simulado, sem chamada real |
| Revit, AutoCAD, Autodesk APS, Unreal | **Não implementadas.** A tela Configurações mostra isso |
| Blender | Instalado nesta máquina (5.3), sem ligação direta. O caminho é exportar IFC |

## 7. Testes

| Conjunto | Resultado |
|---|---|
| Registro de agentes e skills, e segurança | 28 de 28 |
| NEXUS e workflows | 35 de 35 |
| VIS-04 e IA | 42 de 42 |
| Infraestrutura, backup, eventos e armazenamento | 10 de 10 |
| Programa instalado: entrada, Claude Code, banco e restauração | 12 de 12 |
| Navegação e colisão do passeio | 6 de 6 |
| Interface no Chrome, em tamanho de computador e de celular | 15 de 15 |

Cada teste de interface falha se a página registrar erro no console. O primeiro acesso, com criação do administrador, foi conferido à parte em banco novo e não tem teste permanente. O celular foi emulado: nenhum aparelho físico foi usado.

O instalador também foi usado de verdade, em pasta com acentos e sem Python nem Node à vista: instalar, abrir, entrar, criar projeto, ler um IFC, gerar o passeio, rodar um agente, fazer e restaurar backup, atualizar com o programa aberto, sair e remover.

**Não testado no programa instalado:** outro computador, Windows 10, a entrada no navegador partindo de uma conta desconectada, o menu do ícone por clique e os atalhos e o registro de remoção do Windows.

## 8. O que depende de credenciais ou serviços

| Recurso | O que falta | Enquanto isso |
|---|---|---|
| Agentes redigirem | Claude Code conectado ou, no servidor, `ANTHROPIC_API_KEY`, outra API ou Ollama | Tarefa bloqueada com motivo e entrega manual |
| Busca por significado na memória | Ollama e um modelo de embeddings | Busca por texto em português |
| Publicar para clientes | Servidor, domínio e Docker | Uso local, por uma pessoa |
| Ler RVT | Conta Autodesk APS | Exportar IFC do Revit |
| Arquivos em nuvem própria | Bucket S3 e chaves | Disco local |

## 9. Limitações

- **Sem assinatura digital:** o Windows avisa na instalação. Resolver exige comprar um certificado.
- **OneDrive, só ao rodar pelo código:** os arquivos de clientes ficam por padrão nesta pasta e são sincronizados com a nuvem da Microsoft. Defina `STORAGE_ROOT` fora dela antes de cadastrar clientes reais.
- **Docker não executado.** Pode exigir ajustes na primeira subida.
- **Qualidade dos textos dos agentes pouco avaliada:** houve só tarefas curtas com IA real. Leia tudo antes de usar com clientes.
- **Imagem do passeio:** é renderização em tempo real no navegador, com texturas fotografadas e luz indireta calculada. Fica muito próxima de uma foto, mas não iguala um render offline de horas. As luminárias não projetam sombra própria.
- **Materiais da ficha:** são referência visual do estilo. Marca, lote e fornecedor dependem da especificação do projeto.
- **Placa de vídeo:** computadores sem placa dedicada recebem uma versão mais leve, sem reflexos avançados.
- **Mobiliário ilustrativo:** serve de ambientação e pode ser desligado. Não é especificação.
- **DWG e DXF** são guardados, sem leitura.
- **CREA e CAU** não são consultados. Quem cadastra precisa conferir.
- **Normas:** os agentes apontam o que verificar, mas o sistema não traz o texto das normas.

## 10. Próximas etapas

1. Instalar em um segundo computador, de preferência com Windows 10.
2. Rodar "Novo cliente" com um caso conhecido e avaliar os textos.
3. Enviar um IFC real do escritório e ler o relatório de fidelidade.
4. Assinar o instalador com certificado digital.
5. Para uso com equipe e clientes: subir o Docker em um servidor de teste e fazer uma revisão de segurança externa.
