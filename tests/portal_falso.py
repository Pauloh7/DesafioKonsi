"""Portal falso que imita o que o robô espera do portal do desafio, para testar sem rede.

O portal real saiu do ar (em 20/12/2026 nem o domínio nem o bucket da página de login
existiam mais), e não há cópia das páginas dele. Este portal segue só o que o código
do robô usa: campos ``usuario`` e ``senha``, botão ``#botao``, uma chamada da página a
``/usuario/logado`` com o token da sessão e a listagem em ``/offline/listagem/<cpf>``.
Não prova que o portal real se comportava assim.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PAGINA_LOGIN = """<!doctype html>
<html><body>
<input name="usuario"><input name="senha" type="password">
<button id="botao" onclick="entrar()">Entrar</button>
<script>
function entrar() {
  const usuario = document.querySelector('[name=usuario]').value;
  fetch('/usuario/logado', {method: 'POST', headers: {'Authorization': 'Bearer tok-' + usuario}});
}
</script>
</body></html>"""

BENEFICIOS = {"21612390587": [{"nb": "1365628920", "especie": "aposentadoria"}]}
"""CPF (só dígitos) com benefício no portal falso."""

CPF_COM_ERRO = "00000000000"
"""CPF para o qual a listagem do portal falso responde HTTP 500."""

CPF_SEM_JSON = "11111111111"
"""CPF para o qual a listagem do portal falso responde HTML em vez de JSON."""


class _Portal(BaseHTTPRequestHandler):
    """Responde a página de login e a API do portal falso."""

    def log_message(self, *args: object) -> None:
        """Não escreve cada requisição no terminal dos testes."""

    def _responder(self, status: int, corpo: str, tipo: str) -> None:
        """Envia uma resposta completa.

        Args:
            status (int): Código HTTP.
            corpo (str): Corpo da resposta.
            tipo (str): Content-Type.
        """

        dados = corpo.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self) -> None:
        """Serve a página de login e a listagem de benefícios."""

        if self.path == "/":
            self._responder(200, PAGINA_LOGIN, "text/html; charset=utf-8")
            return
        if self.path.startswith("/offline/listagem/"):
            if self.headers.get("Authorization") != "Bearer tok-usuario-teste":
                self._responder(401, '{"erro": "sem sessão"}', "application/json")
                return
            cpf = self.path.rsplit("/", 1)[1].replace(".", "").replace("-", "")
            if cpf == CPF_COM_ERRO:
                self._responder(500, '{"erro": "interno"}', "application/json")
            elif cpf == CPF_SEM_JSON:
                self._responder(200, "<html>manutenção</html>", "text/html")
            else:
                corpo = json.dumps({"beneficios": BENEFICIOS.get(cpf, [])})
                self._responder(200, corpo, "application/json")
            return
        self._responder(404, "", "text/plain")

    def do_POST(self) -> None:
        """Aceita a chamada de login feita pela página."""

        if self.path == "/usuario/logado":
            self._responder(200, '{"logado": true}', "application/json")
            return
        self._responder(404, "", "text/plain")


def iniciar() -> tuple[ThreadingHTTPServer, str]:
    """Sobe o portal falso numa porta livre de localhost.

    Returns:
        tuple[ThreadingHTTPServer, str]: O servidor (para ``shutdown``) e a URL raiz.
    """

    servidor = ThreadingHTTPServer(("127.0.0.1", 0), _Portal)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    return servidor, f"http://127.0.0.1:{servidor.server_address[1]}"
