# DesafioKonsi

Projeto desenvolvido a partir de desafio feito pela empresa Konsi (2023).

## Descrição

API que recebe o CPF de um cliente e as credenciais de acesso a um portal de consulta de benefícios. Um robô com Selenium entra no portal com essas credenciais, lê o token de sessão da requisição que a própria página faz ao fazer login e, com ele, consulta a listagem de benefícios do CPF. A API devolve o número do benefício encontrado.

## Situação do portal

O portal do desafio saiu do ar. Em 20/12/2026:

- o domínio `extratoclube.com.br` não existia mais no DNS;
- o bucket da página de login (`ionic-application`, no S3) tinha sido apagado (`NoSuchBucket`);
- o endereço da API no Elastic Beanstalk não existia mais no DNS.

Por isso o fluxo completo é testado contra um **portal falso** local (`tests/portal_falso.py`), que segue só o que o robô usa: os campos `usuario` e `senha`, o botão `#botao`, a chamada da página a `/usuario/logado` e a listagem em `/offline/listagem/<cpf>`. Ele mostra que o código funciona como escrito, não que o portal real se comportava assim. Não há cópia das páginas do portal real.

## Como funciona

- `crawler/selenium_util.py`: abre o Chrome com o Selenium 4. O chromedriver não fica no projeto: o Selenium Manager baixa o que combina com o Chrome instalado. Os cabeçalhos das requisições da página são lidos do log de rede do próprio Chrome (`goog:loggingPrefs`), sem proxy.
- `crawler/robo_extrator.py`: faz o login, espera a página chamar `/usuario/logado`, reaproveita os cabeçalhos dessa chamada (com o token) na consulta da listagem e fecha o navegador ao fim de cada tentativa.
- `api/router.py`: rota `POST /search_cpf/`.

Respostas da consulta:

| Listagem | Resposta da API |
|---|---|
| HTTP 200 em JSON, com `nb` | `{"numero_do_beneficio": "<nb>"}` |
| HTTP 200 em JSON, sem nenhum `nb` | `{"detalhes": "Não foram encontrados benefícios para o CPF informado."}` |
| Outro status, resposta fora de JSON, login sem a chamada a `/usuario/logado` | HTTP 500 |

Sem o portal real, não foi possível conferir como ele respondia a um CPF sem benefício. A regra "JSON sem `nb` = sem benefício" vem do código original do desafio.

## Dependências

- Python 3.12
- Google Chrome instalado (o Selenium Manager baixa o chromedriver na primeira execução, então precisa de internet nessa hora)

## Instalação

```
git clone https://github.com/Pauloh7/DesafioKonsi.git
cd DesafioKonsi
python -m venv .venv
.venv/Scripts/activate        # Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
```

## Executando

```
uvicorn api.router:app --reload
```

Requisição:

```
POST http://127.0.0.1:8000/search_cpf/
{
  "cpf": "cpf_buscado",
  "login": "usuario_de_acesso",
  "senha": "senha_de_acesso"
}
```

## Testes

```
python -m pytest tests -v
```

Os testes sobem o portal falso em `127.0.0.1` e abrem o Chrome sem janela. O teste contra o portal real (`test_search_cpf_portal_real`) só roda com as variáveis `USERKONSI` e `SENHAKONSI` definidas; sem elas, é pulado.

## Docker

```
docker build -t konsi .
docker run -p 8000:8000 konsi
```

A imagem instala o Google Chrome. O CI monta a imagem e abre uma página com o Chrome dentro do container.

## Licença

O código está sob a [licença MIT](LICENSE).

## Autor

[Paulo Henrique De Souza Gomes](https://www.linkedin.com/in/paulo-henrique-4a849139/)
