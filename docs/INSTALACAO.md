# Guia de instalação

## Antes de começar

Você precisa de Windows 10 ou 11 de 64 bits, cerca de 700 MB livres, Edge ou Chrome, e o Claude Code com uma conta que dê acesso a ele.

Ainda não tem o Claude Code? Instale pela [página oficial](https://claude.com/claude-code). O aplicativo Claude para Windows também serve, depois de abrir a aba Code uma vez. Se preferir deixar para depois, o AAE Corporation mostra o caminho na primeira abertura.

## 1. Baixar

Na [página de versões](../../../releases/latest), baixe `AAE-Corporation-…-Windows.zip` (cerca de 240 MB). Baixe só dessa página.

Para conferir se o arquivo chegou íntegro, compare o código abaixo com o do arquivo `.sha256` da mesma página:

```powershell
Get-FileHash "$HOME\Downloads\AAE-Corporation-*-Windows.zip"
```

## 2. Instalar

1. Clique no ZIP com o botão direito e escolha **Extrair tudo**. Não abra o instalador de dentro do ZIP.
2. Abra **Instalar AAE Corporation.exe**.
3. Se aparecer "O Windows protegeu o computador", leia a caixa abaixo.
4. Clique em **Instalar** e, no fim, em **Abrir**.

![Janela do instalador, com o botão Instalar](imagens/instalador.jpg)

> **Por que o Windows avisa?** O instalador não tem assinatura digital, um certificado pago que identifica o autor. O Windows avisa sobre todo programa sem ela. Se você baixou da página oficial e o código do passo 1 confere, clique em **Mais informações** e em **Executar assim mesmo**. Se não confere, apague o arquivo.

A instalação vale só para o seu usuário e não pede senha de administrador. O ícone fica na área de trabalho e no menu Iniciar.

## 3. Entrar com a sua conta

O programa não tem cadastro nem senha própria. Ele usa a conta em que você entrou no Claude Code.

| O que a tela mostra | O que fazer |
|---|---|
| Nada: o programa abre direto | Sua conta já estava conectada. Depois de **Sair**, clique em **Entrar com esta conta** |
| Entre com a sua conta no Claude Code | Clique em **Conectar o Claude Code**. A página de entrada abre no navegador. Conclua lá e o programa entra sozinho |
| Claude Code ainda não está neste computador | Instale pela página oficial e volte. A tela percebe sozinha |
| Este estúdio foi criado com outra conta | Entre com a conta anterior no Claude Code ou passe o estúdio, com todos os projetos, para a atual |

![Tela de entrada, com o botão Conectar o Claude Code](imagens/conectar.jpg)

## 4. Primeiro projeto

1. Em **Projetos**, cadastre o cliente e crie o projeto.
2. Preencha o **Briefing** só com o que foi confirmado.
3. Em **Trabalho**, escreva um pedido ou inicie o fluxo **Novo cliente**.
4. Para o passeio 3D, envie um arquivo IFC em **Arquivos**, na pasta de modelos BIM, e gere a versão em **Experiência**.

Se você tem CREA ou CAU e vai aprovar documentos técnicos, informe o registro em **Configurações, Pessoas**.

## Usar e fechar

Fechar a janela não para os agentes. O programa continua no ícone ao lado do relógio (às vezes escondido na setinha). Clique nele com o botão direito para:

- **Abrir** a janela de novo;
- ver a **Pasta dos meus dados**;
- **Restaurar backup**;
- **Sair**, que encerra tudo.

## Atualizar

Baixe a versão nova e instale por cima. O instalador fecha o programa, troca os arquivos e mantém seus projetos.

## Backup

O programa faz um backup por dia enquanto está aberto e guarda na pasta `backups` dos seus dados. Você também pode gerar um em **Configurações, Backups**.

**Copie os backups para outro lugar**, como um HD externo. Eles contêm os dados dos seus clientes, então escolha um lugar seguro.

Para voltar a um backup, ou levar o estúdio para outro computador, use **Restaurar backup** no ícone ao lado do relógio. Os dados atuais não são apagados: vão para uma pasta `anterior-…`, ao lado. Quando tiver certeza de que não precisa dela, apague-a você.

## Remover

Em **Configurações do Windows, Aplicativos**, procure AAE Corporation e desinstale. Seus projetos e backups **continuam** em:

```
%LOCALAPPDATA%\AAE Corporation
```

Para apagar tudo, inclusive os projetos, exclua essa pasta depois de desinstalar. Não há como desfazer.

## Problemas comuns

| Sintoma | O que fazer |
|---|---|
| "As portas 47600 e 47601 estão em uso" | Outro programa usa essas portas, ou outro usuário deste Windows está com o AAE Corporation aberto. Feche-o ou reinicie o computador |
| A tela pede para abrir pelo ícone | Você abriu o endereço direto no navegador ou reiniciou o programa. Abra pelo ícone |
| Tarefa bloqueada com "não está conectado" | Sua entrada no Claude Code venceu. Saia do AAE Corporation pelo seu nome, no menu, e conecte de novo |
| "O limite de uso da sua conta Claude foi atingido" | Espere o limite renovar e clique em **Tentar de novo** na tarefa |
| "O Claude Code encerrou antes de responder" | Atualize-o com o comando abaixo |
| O antivírus bloqueou o programa | Confira o código do passo 1. Se estiver certo, libere o programa no antivírus |
| O passeio fica lento | Feche outros programas e atualize o driver da placa de vídeo |
| O modelo não abre | Exporte de novo em IFC, só com a arquitetura |
| "O AAE Corporation está fechado ou sem conexão" | A janela ficou aberta depois que o programa foi encerrado. Feche-a e abra pelo ícone |
| O programa não abre | Veja `registros\aae.log` na pasta dos seus dados |

```powershell
claude update
```

Ao pedir ajuda no GitHub, **não publique** registros, backups nem arquivos de clientes: as páginas de lá podem ser públicas.
