from collections.abc import Iterator

import pytest

from tests import portal_falso


@pytest.fixture(scope="session")
def url_portal() -> Iterator[str]:
    """Sobe o portal falso uma vez para todos os testes.

    Yields:
        str: URL raiz do portal falso.
    """

    servidor, url = portal_falso.iniciar()
    yield url
    servidor.shutdown()
