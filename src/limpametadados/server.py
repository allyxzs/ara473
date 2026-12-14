"""Servidor local 127.0.0.1:4730 com API JSON (200/400/404/405)."""
import base64
import binascii
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .core import PORTA, ErroFormato, demo, inspecionar, limpar, nome_limpo
from .web import pagina

LIMITE_BYTES = 25 * 1024 * 1024
_ROTAS_GET = ("/", "/api/saude", "/api/demo")
_ROTAS_POST = ("/api/inspecionar", "/api/limpar")


class Manipulador(BaseHTTPRequestHandler):
    def log_message(self, *args):  # silêncio na sala escura
        pass

    def _json(self, codigo, obj):
        corpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        rota = self.path.split("?", 1)[0]
        if rota == "/":
            corpo = pagina().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
        elif rota == "/api/saude":
            self._json(200, {"ok": True, "agente": "ara473-limpametadados",
                             "porta": PORTA})
        elif rota == "/api/demo":
            self._json(200, demo())
        elif rota in _ROTAS_POST:
            self._json(405, {"erro": f"use POST {rota}"})
        else:
            self._json(404, {"erro": "rota não encontrada"})

    def do_POST(self):
        rota = self.path.split("?", 1)[0]
        if rota in _ROTAS_GET:
            self._json(405, {"erro": "método não permitido nesta rota"})
            return
        if rota not in _ROTAS_POST:
            self._json(404, {"erro": "rota não encontrada"})
            return
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            tamanho = 0
        if tamanho <= 0 or tamanho > LIMITE_BYTES * 2:
            self._json(400, {"erro": "corpo vazio ou acima do limite de 25 MB"})
            return
        try:
            dados = json.loads(self.rfile.read(tamanho) or b"{}")
            nome = str(dados.get("nome") or "arquivo")
            bruto = base64.b64decode(str(dados.get("conteudo_base64") or ""),
                                     validate=True)
        except (ValueError, binascii.Error, json.JSONDecodeError):
            self._json(400, {"erro": "JSON inválido ou conteudo_base64 quebrado"})
            return
        if not bruto or len(bruto) > LIMITE_BYTES:
            self._json(400, {"erro": "arquivo vazio ou acima de 25 MB"})
            return
        try:
            if rota == "/api/inspecionar":
                rel = inspecionar(bruto)
                rel["nome"] = nome
                self._json(200, rel)
            else:
                limpo, antes, depois = limpar(bruto)
                self._json(200, {
                    "nome": nome,
                    "nome_sugerido": nome_limpo(nome),
                    "antes": antes,
                    "depois": depois,
                    "limpo_base64": base64.b64encode(limpo).decode(),
                })
        except ErroFormato as e:
            self._json(400, {"erro": str(e)})

    def _metodo_nao_permitido(self):
        rota = self.path.split("?", 1)[0]
        if rota in _ROTAS_GET + _ROTAS_POST:
            self._json(405, {"erro": "método não permitido nesta rota"})
        else:
            self._json(404, {"erro": "rota não encontrada"})

    do_PUT = _metodo_nao_permitido
    do_DELETE = _metodo_nao_permitido
    do_PATCH = _metodo_nao_permitido


def servir(porta=PORTA):
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), Manipulador)
    print(f"ARA 473 LimpaMetadados em http://127.0.0.1:{porta} "
          f"(só nesta máquina; Ctrl+C para apagar a luz)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nluz apagada.")
    finally:
        servidor.server_close()
