import logging
import time
from typing import Any

import requests
from tenacity import (
    retry,
    wait_fixed,
    stop_after_attempt,
)

from crawler.selenium_util import (
    open_selenium,
    find_element_by_xpath_with_click,
    request_headers,
    send_keys_by_name,
)


logger = logging.getLogger()

URL_CONSULTA = "http://extratoblubeapp-env.eba-mvegshhd.sa-east-1.elasticbeanstalk.com"
"""API do portal do desafio (fora do ar: o endereço não existe mais no DNS em 20/12/2026)."""

URL_PAGINA_LOGIN = "http://ionic-application.s3-website-sa-east-1.amazonaws.com/"
"""Página de login do portal do desafio (fora do ar: bucket apagado em 20/12/2026)."""


class RespostaNaoReconhecida(Exception):
    """A API respondeu algo que não é a listagem de benefícios esperada."""


def _numeros_de_beneficio(dado: Any) -> list[str]:
    """Junta os valores das chaves ``nb`` de um JSON, em qualquer nível.

    Args:
        dado (Any): JSON já decodificado.

    Returns:
        list[str]: Os números de benefício na ordem em que aparecem.
    """

    if isinstance(dado, dict):
        numeros = [str(dado["nb"])] if "nb" in dado else []
        for valor in dado.values():
            numeros.extend(_numeros_de_beneficio(valor))
        return numeros
    if isinstance(dado, list):
        return [numero for item in dado for numero in _numeros_de_beneficio(item)]
    return []


class RoboExtrator:
    """Entra no portal com as credenciais do cliente e consulta o benefício de um CPF."""

    def __init__(
        self,
        url_consulta: str = URL_CONSULTA,
        url_pagina_login: str = URL_PAGINA_LOGIN,
        headless: bool = True,
        espera_login: float = 10.0,
    ) -> None:
        """Guarda os endereços do portal.

        Args:
            url_consulta (str): Raiz da API do portal.
            url_pagina_login (str): Página de login aberta no navegador.
            headless (bool): Abre o navegador sem janela.
            espera_login (float): Segundos de espera pela requisição de login da página.
        """

        self.browser = None
        self.urlconsulta = url_consulta.rstrip("/")
        self.url_pagina_login = url_pagina_login
        self.headless = headless
        self.espera_login = espera_login
        self.headers = None

    def get_page_login(self) -> None:
        """Abre a página de login no navegador."""

        try:
            self.browser.get(self.url_pagina_login)
        except Exception as e:
            logger.exception(e)
            raise

    def set_credentials(self, login: str, senha: str) -> None:
        """Busca inputs de usuário e senha, os preenche e clica no botão para requisitar acesso

        Args:
            login (str): Usuário do requisitante
            senha(str): Senha do requisitante
        """

        send_keys_by_name(self.browser, "usuario", login)
        send_keys_by_name(self.browser, "senha", senha)
        find_element_by_xpath_with_click(self.browser, '//*[@id="botao"]')

    def _cabecalhos_do_login(self) -> dict[str, str]:
        """Espera a página chamar ``/usuario/logado`` e devolve os cabeçalhos dessa chamada.

        Returns:
            dict[str, str]: Cabeçalhos da requisição de login, com o token da sessão.

        Raises:
            TimeoutError: A página não fez a requisição dentro de ``espera_login``.
        """

        url_logado = f"{self.urlconsulta}/usuario/logado"
        limite = time.monotonic() + self.espera_login
        while time.monotonic() < limite:
            cabecalhos = request_headers(self.browser, url_logado)
            if cabecalhos is not None:
                return cabecalhos
            time.sleep(0.5)
        raise TimeoutError(f"a página não chamou {url_logado}")

    @retry(wait=wait_fixed(1), stop=stop_after_attempt(5), reraise=True)
    def extract_cpf_info(self, cpf: str, login: str, senha: str) -> str | None:
        """Executa extração do número de benefício

        Args:
            cpf (str): Cpf a ter benefício extraído
            login (str): Usuário do requisitante
            senha (str): Senha do requisitante

        Returns:
            str | None: Número do benefício, ou None se a listagem veio sem nenhum.

        Raises:
            RespostaNaoReconhecida: A API não devolveu HTTP 200 com JSON.
            TimeoutError: A página de login não chamou a API.
        """

        self.browser = open_selenium(headless=self.headless)
        try:
            self.get_page_login()
            self.set_credentials(login, senha)
            self.headers = self._cabecalhos_do_login()

            resposta = requests.get(
                f"{self.urlconsulta}/offline/listagem/{cpf}",
                headers=self.headers,
                timeout=30,
            )
            if resposta.status_code != 200:
                raise RespostaNaoReconhecida(f"listagem respondeu HTTP {resposta.status_code}")
            try:
                listagem = resposta.json()
            except ValueError as e:
                raise RespostaNaoReconhecida("listagem não veio em JSON") from e

            numeros = _numeros_de_beneficio(listagem)
            return numeros[0] if numeros else None
        except Exception as e:
            logger.exception(e)
            raise
        finally:
            self.browser.quit()
            self.browser = None
