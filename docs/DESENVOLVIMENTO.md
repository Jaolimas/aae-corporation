# Desenvolvimento

Para quem quer mudar o programa ou usá-lo em um servidor. Para só usar, siga o [guia de instalação](INSTALACAO.md).

## Rodar a partir do código

Requer Python 3.12 e Node 24. O PostgreSQL vem embutido e guarda os dados em `C:\Users\<você>\.aae`, fora do OneDrive.

1. Instale (uma vez), na pasta do projeto:

```powershell
py -3.12 -m venv $HOME\.aae\venv
```
```powershell
& $HOME\.aae\venv\Scripts\python.exe -m pip install -e ".[dev]"
```
```powershell
npm --prefix frontend ci
```
```powershell
npm --prefix frontend run build
```

2. Copie a configuração e edite o que precisar:

```powershell
Copy-Item .env.example .env
```

3. Ligue a API em um terminal:

```powershell
& $HOME\.aae\venv\Scripts\python.exe -m aae.cli serve
```

4. Ligue o site em outro:

```powershell
npm --prefix frontend start
```

5. Abra http://localhost:3000. No primeiro acesso, a tela pede que você crie o administrador.

Para conhecer o sistema com uma casa fictícia, identificada como demonstração:

```powershell
& $HOME\.aae\venv\Scripts\python.exe -m aae.cli seed-demo
```

## Ligar os agentes de IA

Sem um provedor, workflows, aprovações, cronograma, orçamento e a experiência 3D funcionam, mas cada tarefa de redação fica **bloqueada** até alguém entregá-la manualmente. Preencha uma opção no `.env` e reinicie a API:

| Opção | Variável | Os dados saem da sua rede? |
|---|---|---|
| Anthropic | `ANTHROPIC_API_KEY` | Sim |
| Compatível com OpenAI | `OPENAI_COMPAT_BASE_URL`, `OPENAI_COMPAT_API_KEY` | Depende do endereço |
| Ollama | `OLLAMA_BASE_URL` | Não |

Com Ollama ou API compatível, cadastre também o modelo em Configurações, IA e custos. Use "Testar conexão" na mesma tela. Limites iniciais: US$ 100 por mês na empresa e US$ 40 por projeto.

O modelo do nível avançado, Claude Opus 5.6, exige que a organização na Anthropic aceite retenção de dados por 30 dias. Se um pedido for recusado pelos filtros do modelo, a API usa automaticamente um modelo alternativo da própria Anthropic.

## Produção com Docker

Preencha no `.env`: `POSTGRES_PASSWORD`, `REDIS_PASSWORD`, `AAE_SETUP_TOKEN` e `SITE_ADDRESS` (seu domínio). Use senhas só com letras e números, pois elas entram em endereços de conexão.

```powershell
docker compose up -d --build
```

O Caddy emite o certificado HTTPS do domínio. **Esta configuração ainda não foi executada**: a máquina de desenvolvimento não tem Docker. Valide em um servidor de teste antes de usar com clientes.

## Testes

```powershell
& $HOME\.aae\venv\Scripts\python.exe -m pytest
```
```powershell
$env:AAE_PYTHON="$HOME\.aae\venv\Scripts\python.exe"; npm --prefix frontend test
```
```powershell
npm --prefix frontend run test:e2e
```

Os testes de interface usam o Chrome instalado, precisam do `build` feito e das portas 3000 e 8000 livres. Eles sobem servidores próprios com banco descartável e se recusam a rodar sobre um sistema já ligado.

## Gerar o instalador

Com o ambiente acima pronto, em Windows de 64 bits:

```powershell
& $HOME\.aae\venv\Scripts\python.exe scripts\empacotar.py
```

Leva cerca de um minuto e meio e cria em `dist/` o ZIP e o arquivo `.sha256`. O script junta uma cópia do Python, do Node e do PostgreSQL usados no ambiente, o site compilado e as definições dos agentes. O instalador é compilado pelo `csc.exe`, que já vem no Windows. A montagem usa `~/.aae/montagem`; mude com `AAE_BUILD_DIR`.

Para publicar uma versão nova:

1. Aumente `version` em `pyproject.toml`.
2. Rode todos os testes.
3. Gere o instalador e instale em uma pasta de teste:

```powershell
& ".\Instalar AAE Corporation.exe" /silencioso /sem-atalhos "/pasta=C:\Teste\AAE"
```

4. Crie a versão no GitHub e anexe o ZIP e o `.sha256`. Eles não entram no repositório: o GitHub recusa arquivos acima de 100 MB.

## Como o programa instalado difere do servidor

| | Instalado (`AAE_DESKTOP`) | Servidor |
|---|---|---|
| Entrada | Conta conectada no Claude Code, mais uma chave nova a cada abertura | E-mail e senha |
| IA | Claude Code do computador | Chave de API ou Ollama |
| Pessoas | Uma | Equipe e clientes, com seis perfis |
| Endereço | Só `127.0.0.1`, portas 47600 e 47601 | Domínio com HTTPS |
| Banco | PostgreSQL embutido, com senha própria | PostgreSQL externo |

O provedor `claude_code` só liga no modo instalado, porque a conta de uma pessoa não pode atender outras.
