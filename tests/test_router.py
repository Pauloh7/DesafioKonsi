import os

import pytest
from fastapi.testclient import TestClient

import api.router
from api.router import app
from crawler.robo_extrator import RoboExtrator
from tests.portal_falso import CPF_COM_ERRO, CPF_SEM_JSON


@pytest.fixture
def cliente_portal_falso(url_portal: str, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Cliente da API com o robô apontado para o portal falso.

    Args:
        url_portal (str): URL raiz do portal falso.
        monkeypatch (pytest.MonkeyPatch): Troca o robô usado pela rota.

    Returns:
        TestClient: Cliente da API.
    """

    monkeypatch.setattr(
        api.router,
        "RoboExtrator",
        lambda: RoboExtrator(url_consulta=url_portal, url_pagina_login=f"{url_portal}/", espera_login=5),
    )
    return TestClient(app)


def _consultar(cliente: TestClient, cpf: str) -> tuple[int, dict]:
    """Chama a rota com as credenciais do portal falso.

    Args:
        cliente (TestClient): Cliente da API.
        cpf (str): CPF consultado.

    Returns:
        tuple[int, dict]: Status HTTP e corpo da resposta.
    """

    resposta = cliente.post(
        "/search_cpf/",
        json={"cpf": cpf, "login": "usuario-teste", "senha": "senha-teste"},
    )
    return resposta.status_code, resposta.json()


class TestRouterPortalFalso:
    def test_cpf_com_beneficio(self, cliente_portal_falso: TestClient) -> None:
        """O fluxo inteiro (login, token, listagem) devolve o número do benefício."""

        assert _consultar(cliente_portal_falso, "216.123.905-87") == (
            200,
            {"numero_do_beneficio": "1365628920"},
        )

    def test_cpf_com_listagem_vazia(self, cliente_portal_falso: TestClient) -> None:
        """Listagem em JSON sem benefício é a única resposta que vira "não encontrado"."""

        assert _consultar(cliente_portal_falso, "222.333.444-55") == (
            200,
            {"detalhes": "Não foram encontrados benefícios para o CPF informado."},
        )

    @pytest.mark.parametrize("cpf", [CPF_COM_ERRO, CPF_SEM_JSON])
    def test_resposta_nao_reconhecida_e_erro(self, cliente_portal_falso: TestClient, cpf: str) -> None:
        """HTTP 500 ou HTML na listagem é erro, nunca "não encontrado"."""

        status, corpo = _consultar(cliente_portal_falso, cpf)
        assert status == 500
        assert corpo == {"detail": "Erro ao processar a requisição."}


@pytest.mark.skipif(
    not (os.environ.get("USERKONSI") and os.environ.get("SENHAKONSI")),
    reason="precisa das credenciais do desafio (USERKONSI e SENHAKONSI); o portal real saiu do ar",
)
def test_search_cpf_portal_real() -> None:
    """Consulta o portal real do desafio, se ele e as credenciais existirem."""

    cliente = TestClient(app)
    numero_beneficio = cliente.post(
        "/search_cpf/",
        json={
            "cpf": "216.123.905-87",
            "login": os.environ["USERKONSI"],
            "senha": os.environ["SENHAKONSI"],
        },
    ).json()
    assert numero_beneficio == {"numero_do_beneficio": "1365628920"}
