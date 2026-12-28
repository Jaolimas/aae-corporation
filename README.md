# AAE Corporation

Um estúdio de arquitetura e engenharia residencial no seu computador. Você descreve o projeto, 47 agentes de IA preparam os estudos e documentos, e você decide. A partir do modelo da casa em IFC, o programa cria um passeio 3D com materiais fotografados.

![Passeio 3D da casa de demonstração, com lista de ambientes, estilos e luz](docs/imagens/experiencia.jpg)

**[Baixar para Windows](../../releases/latest)** · [Guia de instalação](docs/INSTALACAO.md) · [Como funciona](docs/COMO-FUNCIONA.md)

## O que ele faz

- **Organiza o projeto:** clientes, briefing, arquivos com versão, cronograma com caminho crítico, orçamento com a fonte de cada valor e histórico de tudo.
- **Põe agentes para trabalhar:** você escreve um pedido e o NEXUS, o coordenador, escolhe o agente. Também há oito fluxos prontos, do primeiro contato à entrega final.
- **Mostra a casa:** planta interativa, modelo 3D, passeio em primeira pessoa, cinco estilos de interior e luz de dia, pôr do sol e noite. Com mais de um andar, você escolhe por onde começar.
- **Deixa a decisão com você:** nenhum agente aprova, publica, gasta ou apaga. Documento técnico só vira definitivo com a aprovação de um profissional com CREA ou CAU.
- **Não inventa:** quando falta um dado, o agente aponta a falta em vez de preencher.

![Tela de um projeto, com pedido ao NEXUS, etapas e fluxos de trabalho](docs/imagens/projeto.jpg)

## Do que você precisa

| Item | Detalhe |
|---|---|
| Windows | 10 ou 11, 64 bits |
| Espaço | Cerca de 700 MB, mais os seus projetos |
| Memória | 8 GB ou mais |
| Navegador | Edge ou Chrome |
| [Claude Code](https://claude.com/claude-code) | Instalado e com uma conta que dê acesso a ele |
| Placa de vídeo dedicada | Opcional. Melhora os reflexos do passeio |

Python, Node e banco de dados já vêm no instalador.

## Instalar

1. Baixe `AAE-Corporation-…-Windows.zip` na [página de versões](../../releases/latest).
2. Clique nele com o botão direito e escolha **Extrair tudo**.
3. Abra **Instalar AAE Corporation.exe** e clique em **Instalar**.
4. Abra o programa. Se o Claude Code já está conectado, ele entra sozinho; se não, clique em **Conectar o Claude Code**.

O programa ainda não tem assinatura digital, e por isso o Windows mostra um aviso na instalação. O [guia de instalação](docs/INSTALACAO.md) explica esse aviso, como conferir o arquivo, como atualizar, voltar a um backup e remover.

## A IA é a da sua conta

O programa não tem IA própria nem cobra por ela. Os agentes usam o Claude Code instalado no seu computador, com a conta em que **você** entrou. **Não é preciso chave de API**, e o consumo conta nos limites do seu plano.

A entrada acontece no próprio Claude Code. O AAE Corporation não vê, não pede e não guarda sua senha.

## Seus dados

Projetos, arquivos e banco ficam no seu computador. O que um agente lê para trabalhar, como o briefing, vai para a Anthropic pela sua conta. O endereço do terreno nunca é enviado aos agentes por campo próprio, mas o que você escrever em textos e arquivos pode ser. Detalhes em [Como funciona](docs/COMO-FUNCIONA.md#privacidade).

## Limites que você deve conhecer

- Os textos e estudos dos agentes são **preliminares**. Não substituem projeto executivo nem responsabilidade técnica de profissional habilitado.
- O passeio lê **IFC**. Arquivos RVT precisam ser exportados do Revit em IFC; DWG e DXF são guardados, mas não lidos.
- Mobiliário, jardim e materiais do passeio são ilustrativos, salvo o que vier do modelo.
- O programa instalado é de uma pessoa. Para equipe e clientes, use a versão de servidor.

A lista completa, com o que foi e o que não foi testado, está no [relatório](docs/RELATORIO.md).

## Documentação

| Para | Leia |
|---|---|
| Instalar, atualizar, remover e resolver problemas | [Instalação](docs/INSTALACAO.md) |
| Entender o programa e a privacidade | [Como funciona](docs/COMO-FUNCIONA.md) |
| Usar no dia a dia | [Operação](docs/OPERACAO.md) |
| Conhecer a equipe de IA | [Agentes](docs/AGENTES.md), [skills](docs/SKILLS.md) e [workflows](docs/WORKFLOWS.md) |
| Mudar o código ou usar em servidor | [Desenvolvimento](docs/DESENVOLVIMENTO.md), [arquitetura](docs/ARQUITETURA.md) e [API](docs/API.md) |
| Ver o que foi testado | [Relatório](docs/RELATORIO.md) |
| Conferir licenças de imagens e componentes | [Créditos](docs/CREDITOS.md) |

## Licença

Todos os direitos reservados. Você pode baixar e usar o programa sem custo, inclusive no trabalho, e o que criar com ele é seu. Copiar, modificar, redistribuir ou vender o código ou o programa depende de autorização por escrito. Veja o [texto completo](LICENSE). Componentes de terceiros seguem as próprias licenças, listadas em [Créditos](docs/CREDITOS.md).

## Aviso

Projeto independente. Não é produto da Anthropic, da Apple nem da Autodesk, e não tem apoio delas. Claude e Claude Code são marcas da Anthropic. O uso do Claude Code segue os termos da Anthropic aceitos por você.
