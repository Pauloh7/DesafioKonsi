from selenium import webdriver

from crawler.selenium_util import (
    find_element_by_xpath_with_click,
    open_selenium,
    request_headers,
    send_keys_by_name,
)


class TestSeleniumUtil:
    def test_open_selenium_sem_chromedriver_no_projeto(self) -> None:
        """O Selenium Manager acha o driver sozinho e o navegador abre uma página."""

        browser = open_selenium(headless=True)
        try:
            assert isinstance(browser, webdriver.Chrome)
            browser.get("data:text/html,<title>ok</title>")
            assert browser.title == "ok"
        finally:
            browser.quit()

    def test_request_headers_le_o_token_da_pagina(self, url_portal: str) -> None:
        """Os cabeçalhos que a página manda para a API são lidos do log do Chrome."""

        browser = open_selenium(headless=True)
        try:
            browser.get(f"{url_portal}/")
            send_keys_by_name(browser, "usuario", "usuario-teste")
            find_element_by_xpath_with_click(browser, '//*[@id="botao"]')
            cabecalhos = request_headers(browser, f"{url_portal}/usuario/logado")
            assert cabecalhos is not None
            assert cabecalhos["Authorization"] == "Bearer tok-usuario-teste"
        finally:
            browser.quit()

    def test_request_headers_sem_a_requisicao(self, url_portal: str) -> None:
        """Sem a chamada da página, não há cabeçalhos: None, não um dicionário vazio."""

        browser = open_selenium(headless=True)
        try:
            browser.get(f"{url_portal}/")
            assert request_headers(browser, f"{url_portal}/usuario/logado") is None
        finally:
            browser.quit()
