import json
import logging
import time

from selenium import webdriver
from selenium.webdriver.common.by import By


logger = logging.getLogger()


def open_selenium(headless: bool = False) -> webdriver.Chrome:
    """Abre uma instância do Chrome controlada pelo Selenium.

    O chromedriver não fica no projeto: o Selenium Manager (Selenium 4.6 ou mais
    novo) baixa o que combina com o Chrome instalado. O log de desempenho fica
    ligado para que ``request_headers`` leia os cabeçalhos das requisições feitas
    pela página.

    Args:
        headless (bool): Abre o navegador sem janela.

    Returns:
        webdriver.Chrome: O navegador aberto.
    """

    chrome_options = webdriver.ChromeOptions()
    chrome_options.set_capability("goog:loggingPrefs", {"performance": "ALL"})

    if headless:
        chrome_options.add_argument("--headless=new")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--incognito")

    try:
        return webdriver.Chrome(options=chrome_options)
    except Exception as e:
        logger.exception(e)
        raise


def request_headers(browser: webdriver.Chrome, url: str) -> dict[str, str] | None:
    """Devolve os cabeçalhos da última requisição da página para ``url``.

    Lê os eventos ``Network.requestWillBeSent`` do log de desempenho do Chrome.
    Os eventos lidos saem do log, então a chamada deve vir depois da requisição.

    Args:
        browser (webdriver.Chrome): Navegador aberto por ``open_selenium``.
        url (str): URL exata da requisição.

    Returns:
        dict[str, str] | None: Os cabeçalhos, ou None se a página não fez a requisição.
    """

    cabecalhos = None
    for entrada in browser.get_log("performance"):
        mensagem = json.loads(entrada["message"])["message"]
        if mensagem.get("method") != "Network.requestWillBeSent":
            continue
        requisicao = mensagem["params"]["request"]
        if requisicao.get("url") == url:
            cabecalhos = dict(requisicao.get("headers", {}))
    return cabecalhos


def find_element_by_xpath_with_click(browser: webdriver.Chrome, element_xpath: str) -> None:
    """Simula clique do mouse em elemento da página com selenium

    Args:
        browser (webdriver.Chrome): Objeto webdriver (janela do navegador)
        element_xpath (str): Xpath do elemento que se deseja o clique
    """

    browser.find_element(By.XPATH, element_xpath).click()
    time.sleep(1)


def send_keys_by_name(browser: webdriver.Chrome, element_name: str, value: str) -> None:
    """Encontra elemento, envia e preenche com valor

    Args:
        browser (webdriver.Chrome): Objeto webdriver  (janela do navegador)
        element_name (str): Nome do elemento a ser encontrado
        value (str): Valor que deve preencher o elemento
    """

    browser.find_element(By.NAME, element_name).send_keys(value)
    time.sleep(1)
