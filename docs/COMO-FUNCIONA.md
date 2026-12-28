# Como funciona

## Em uma frase

Você pede, o NEXUS escolhe o agente, o agente trabalha com a IA da sua conta, e nada se torna definitivo sem uma pessoa aprovar.

## O caminho de um pedido

1. **Você escreve o pedido** ou inicia um fluxo. Exemplo: "Leia o modelo e liste os ambientes e as áreas".
2. **O NEXUS escolhe o agente** e cria a tarefa. Se ela depende de outra, espera.
3. **O agente recebe só o que precisa:** os dados daquele projeto, as instruções da função e as ferramentas permitidas. Ele não vê outros projetos.
4. **O agente consulta** briefing, arquivos, memória ou modelo 3D pelas ferramentas do programa. Cada consulta fica registrada.
5. **O resultado passa por uma conferência:** precisa ter o formato certo e responder a cada critério da tarefa. Se não passa, volta para correção.
6. **O documento nasce como rascunho.** Você lê e, se for o caso, pede a aprovação.

Se faltar uma informação essencial, a tarefa para e o agente pergunta.

## A equipe

São 47 agentes, em número fixo, divididos em dez áreas: direção, atendimento, arquitetura, engenharia, interiores, BIM, visualização, custos, qualidade e infraestrutura. Cada um tem função, limites e skills próprias. Veja [todos os agentes](AGENTES.md).

![Lista de agentes por área](imagens/agentes.jpg)

## Os oito fluxos

Novo cliente, desenvolvimento arquitetônico, engenharia, interiores, BIM e compatibilização, experiência interativa, custos e construção, e entrega final. Cada um é uma sequência de tarefas com pontos de decisão seus. Veja [as etapas](WORKFLOWS.md).

## O passeio 3D

O programa lê o arquivo IFC, reconhece pavimentos, ambientes, paredes, portas e janelas, e monta a casa. Depois aplica materiais fotografados, calcula o sol pela localização e coloca a casa sempre no mesmo cenário verde.

O **relatório de fidelidade** diz o que veio do modelo e o que faltou. Enquanto o modelo não é aprovado, o passeio mostra "Prévia aproximada".

Isso não usa IA: funciona mesmo sem o Claude Code.

## A conexão com o Claude Code

O programa abre o Claude Code que está no seu computador, sem modificá-lo, uma vez para cada tarefa.

- Ele é aberto **sem ferramentas próprias**: não lê seus arquivos, não executa comandos e não usa suas configurações pessoais.
- Tudo o que o agente consulta passa pelas ferramentas do AAE Corporation, com as permissões daquele agente.
- As conversas não ficam salvas no histórico do Claude Code.
- Há três níveis de modelo, conforme a dificuldade: Haiku, Sonnet e Opus. Você pode desligar ou trocar em **Configurações, IA e custos**.

**Consumo.** Cada tarefa gasta parte do limite do seu plano. Um fluxo com dez etapas gasta bem mais que um pedido solto. Se o limite acabar, a tarefa para com o motivo e pode ser repetida depois.

## Privacidade

| Dado | Onde fica |
|---|---|
| Projetos, arquivos, banco e backups | No seu computador, em `%LOCALAPPDATA%\AAE Corporation` |
| O que o agente lê para fazer a tarefa | Enviado à Anthropic pela sua conta, conforme os termos dela |
| Endereço do terreno | Fica no programa. Não é enviado aos agentes pelo campo próprio |
| Sua senha e credencial do Claude | Só no Claude Code. O programa pergunta a ele apenas se você está conectado, com qual e-mail e plano |
| Estatísticas de uso para o autor | Não existem |

Antes de pôr dados de clientes, confira se o contrato com eles permite o uso de IA e reveja as opções de privacidade da sua conta Claude. Evite escrever documentos pessoais e endereços em briefing, pedidos e arquivos: esses textos podem ser lidos pelos agentes.

Os dados no disco não são criptografados pelo programa. Em notebook, ligue o BitLocker ou a criptografia do dispositivo.

## Segurança

- O programa só atende o próprio computador. Ele não abre porta para a rede.
- A cada abertura nasce uma chave nova, que só a janela do programa recebe. Um site ou outro usuário do Windows não entra sem ela.
- O banco exige uma senha gerada na primeira abertura.
- Arquivos de modelo são lidos em um processo separado, com limite de tempo e memória.
- Toda ação importante fica em **Operações, Auditoria**.

## O que uma pessoa sempre decide

Aprovação técnica, publicação para o cliente, valores e exclusões. Aprovação técnica exige registro no CREA ou CAU. O programa **não consulta o conselho**: quem cadastra responde pela informação.
