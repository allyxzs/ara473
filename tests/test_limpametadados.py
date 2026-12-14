"""Testes do ARA 473: amostras sintéticas, limpeza, CLI, API e gráfico."""
import base64
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

RAIZ = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(RAIZ, "src"))

from limpametadados.core import (  # noqa: E402
    ErroFormato, amostras, demo, detectar, inspecionar, limpar, nome_limpo)
from limpametadados.grafico import gerar_svg  # noqa: E402
from limpametadados.server import Manipulador  # noqa: E402


def por_nome():
    return dict(amostras())


class TestInspecao(unittest.TestCase):
    def test_detecta_formatos_pelos_bytes(self):
        esperado = {"foto-praia.jpg": "JPEG", "cartaz.png": "PNG",
                    "contrato.pdf": "PDF", "selo.gif": "GIF"}
        for nome, dados in amostras():
            self.assertEqual(detectar(dados), esperado[nome])

    def test_jpeg_exif_gps_e_comentario(self):
        rel = inspecionar(por_nome()["foto-praia.jpg"])
        campos = {i["campo"]: i["valor"] for i in rel["metadados"]}
        self.assertEqual(campos["Fabricante"], "FotoLab")
        self.assertEqual(campos["Modelo"], "FL-473")
        self.assertEqual(campos["Artista"], "Ana Exemplo")
        self.assertEqual(campos["ISO"], "200")
        self.assertEqual(campos["Coordenadas (decimal)"],
                         "-23.550500, -46.633333")
        self.assertIn("nao compartilhar", campos["COM"])
        self.assertGreaterEqual(rel["sensiveis"], 5)
        self.assertEqual(rel["estrutura"]["dimensoes"], "16×16")

    def test_png_textos_e_exif(self):
        rel = inspecionar(por_nome()["cartaz.png"])
        campos = {i["campo"]: i["valor"] for i in rel["metadados"]}
        self.assertEqual(campos["Author"], "Ana Exemplo")
        self.assertEqual(campos["Title"], "Cartaz — Varal de dezembro")
        self.assertIn("Pinças", campos["Comment"])
        self.assertEqual(campos["Modificado em (tIME)"], "2026-12-14 20:03:00")
        self.assertEqual(rel["estrutura"]["dimensoes"], "8×6")

    def test_pdf_info_xmp_e_id(self):
        rel = inspecionar(por_nome()["contrato.pdf"])
        campos = {i["campo"]: i["valor"] for i in rel["metadados"]}
        self.assertEqual(campos["Autor"], "Ana Exemplo")
        self.assertEqual(campos["Título"], "Contrato de exposicao")
        self.assertIn("ID do arquivo (trailer)", campos)
        self.assertEqual(rel["estrutura"]["versao"], "1.7")
        self.assertEqual(rel["estrutura"]["paginas_aproximadas"], 1)

    def test_gif_comentario_e_app(self):
        rel = inspecionar(por_nome()["selo.gif"])
        self.assertEqual(rel["removiveis"], 2)
        self.assertEqual(rel["estrutura"]["quadros"], 1)

    def test_webp_exif_xmp_e_flags(self):
        def chunk(tipo, corpo):
            return (tipo + struct.pack("<I", len(corpo)) + corpo
                    + (b"\x00" if len(corpo) % 2 else b""))
        vp8x = bytes([0x2E, 0, 0, 0]) + (99).to_bytes(3, "little") \
            + (49).to_bytes(3, "little")
        corpo = (b"WEBP" + chunk(b"VP8X", vp8x)
                 + chunk(b"EXIF", b"II*\x00\x08\x00\x00\x00\x00\x00\x00\x00\x00\x00")
                 + chunk(b"XMP ", b"<x:xmpmeta></x:xmpmeta>")
                 + chunk(b"VP8L", b"\x2f\x00\x00\x00\x00"))
        dados = b"RIFF" + struct.pack("<I", len(corpo)) + corpo
        rel = inspecionar(dados)
        self.assertEqual(rel["formato"], "WebP")
        self.assertEqual(rel["estrutura"]["dimensoes"], "100×50")
        limpo, _antes, depois = limpar(dados)
        self.assertNotIn(b"EXIF", limpo)
        self.assertNotIn(b"XMP ", limpo)
        self.assertEqual(depois["removiveis"], 0)
        # flags EXIF/XMP apagadas, ICC/animação preservadas; RIFF coerente
        self.assertEqual(limpo[20] & 0x0C, 0)
        self.assertEqual(struct.unpack("<I", limpo[4:8])[0], len(limpo) - 8)

    def test_desconhecido_e_vazio(self):
        with self.assertRaises(ErroFormato):
            inspecionar(b"isto nao e imagem")
        with self.assertRaises(ErroFormato):
            inspecionar(b"")


class TestLimpeza(unittest.TestCase):
    def test_todas_as_amostras_zeram_e_original_intacto(self):
        for nome, dados in amostras():
            copia = bytes(dados)
            limpo, antes, depois = limpar(dados)
            self.assertEqual(dados, copia, nome)  # original não muda
            self.assertGreater(antes["removiveis"], 0, nome)
            self.assertEqual(depois["removiveis"], 0, nome)
            self.assertEqual(detectar(limpo), antes["formato"], nome)

    def test_jpeg_limpo_sem_exif_nem_textos(self):
        limpo, _a, _d = limpar(por_nome()["foto-praia.jpg"])
        for vazamento in (b"Exif", b"Ana Exemplo", b"SN473001", b"Photoshop",
                          b"nao compartilhar"):
            self.assertNotIn(vazamento, limpo)
        self.assertTrue(limpo.startswith(b"\xff\xd8"))
        self.assertTrue(limpo.endswith(b"\xff\xd9"))

    def test_png_limpo_mantem_imagem_e_gama(self):
        limpo, _a, _d = limpar(por_nome()["cartaz.png"])
        for vazamento in (b"Ana Exemplo", b"tEXt", b"zTXt", b"iTXt",
                          b"eXIf", b"tIME"):
            self.assertNotIn(vazamento, limpo)
        self.assertIn(b"IHDR", limpo)
        self.assertIn(b"gAMA", limpo)
        self.assertIn(b"IDAT", limpo)

    def test_pdf_limpo_mesmo_tamanho_sem_valores(self):
        original = por_nome()["contrato.pdf"]
        limpo, _a, depois = limpar(original)
        self.assertEqual(len(limpo), len(original))  # xref continua válida
        for vazamento in (b"Ana Exemplo", b"Contrato de exposicao",
                          b"xmpmeta", b"4730AA11"):
            self.assertNotIn(vazamento, limpo)
        self.assertEqual(depois["total"], 0)

    def test_gif_limpo_sem_comentario(self):
        limpo, _a, _d = limpar(por_nome()["selo.gif"])
        self.assertNotIn(b"Ana Exemplo", limpo)
        self.assertTrue(limpo.endswith(b"\x3b"))

    def test_limpar_duas_vezes_e_idempotente(self):
        for _nome, dados in amostras():
            limpo, _a, _d = limpar(dados)
            de_novo, antes2, _d2 = limpar(limpo)
            self.assertEqual(antes2["removiveis"], 0)
            self.assertEqual(de_novo, limpo)

    def test_nome_limpo(self):
        self.assertEqual(nome_limpo("foto.jpg"), "foto-limpo.jpg")
        self.assertEqual(nome_limpo("/tmp/x/cartaz.final.png"),
                         "cartaz.final-limpo.png")
        self.assertEqual(nome_limpo("sem-extensao"), "sem-extensao-limpo")


class TestDemoEGrafico(unittest.TestCase):
    def test_demo_valores_ancora(self):
        rel = demo()
        self.assertEqual(rel["totais"], {
            "arquivos": 4, "itens_antes": 55, "itens_depois": 0,
            "sensiveis": 23, "bytes_antes": 2878, "bytes_depois": 1658,
            "bytes_economizados": 1220})

    def test_demo_deterministica(self):
        self.assertEqual(json.dumps(demo(), sort_keys=True),
                         json.dumps(demo(), sort_keys=True))

    def test_grafico_confere_com_o_arquivo(self):
        caminho = os.path.join(RAIZ, "assets", "grafico.svg")
        with open(caminho, encoding="utf-8") as f:
            self.assertEqual(f.read(), gerar_svg())


class TestCli(unittest.TestCase):
    def rodar(self, *args, cwd=None):
        return subprocess.run(
            [sys.executable, os.path.join(RAIZ, "bin", "ara473"), *args],
            capture_output=True, text=True, cwd=cwd or RAIZ)

    def test_demo_e_help(self):
        r = self.rodar("demo")
        self.assertEqual(r.returncode, 0)
        self.assertIn("55 → 0", r.stdout)
        self.assertIn("-23.550500, -46.633333", r.stdout)
        r = self.rodar("help")
        self.assertEqual(r.returncode, 0)
        self.assertIn("inspecionar", r.stdout)

    def test_inspecionar_e_limpar_em_pasta_limpa(self):
        with tempfile.TemporaryDirectory(prefix="ara473-") as pasta:
            origem = os.path.join(pasta, "foto-praia.jpg")
            dados = por_nome()["foto-praia.jpg"]
            with open(origem, "wb") as f:
                f.write(dados)
            hash_antes = hashlib.sha256(dados).hexdigest()

            r = self.rodar("inspecionar", origem)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("Ana Exemplo", r.stdout)

            r = self.rodar("limpar", origem)
            self.assertEqual(r.returncode, 0, r.stderr)
            saida = os.path.join(pasta, "foto-praia-limpo.jpg")
            self.assertTrue(os.path.exists(saida))
            with open(origem, "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(),
                                 hash_antes)  # original intacto
            with open(saida, "rb") as f:
                self.assertEqual(inspecionar(f.read())["removiveis"], 0)

            # segunda vez: recusa sobrescrever; e recusa limpar sobre si mesmo
            self.assertEqual(self.rodar("limpar", origem).returncode, 2)
            self.assertEqual(
                self.rodar("limpar", origem, "-o", origem).returncode, 2)

    def test_erros(self):
        self.assertEqual(self.rodar("inspecionar", "/nada/ara473.jpg").returncode, 2)
        self.assertEqual(self.rodar("comando-x").returncode, 2)


class TestApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = ThreadingHTTPServer(("127.0.0.1", 0), Manipulador)
        cls.porta = cls.servidor.server_address[1]
        cls.fio = threading.Thread(target=cls.servidor.serve_forever,
                                   daemon=True)
        cls.fio.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def pedir(self, rota, metodo="GET", corpo=None):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}{rota}", method=metodo,
            data=json.dumps(corpo).encode() if corpo is not None else None,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_rotas_e_codigos(self):
        codigo, corpo = self.pedir("/")
        self.assertEqual(codigo, 200)
        self.assertIn("varal", corpo)
        codigo, corpo = self.pedir("/api/saude")
        self.assertEqual((codigo, json.loads(corpo)["porta"]), (200, 4730))
        codigo, corpo = self.pedir("/api/demo")
        self.assertEqual(json.loads(corpo)["totais"]["itens_antes"], 55)
        self.assertEqual(self.pedir("/api/nada")[0], 404)
        self.assertEqual(self.pedir("/api/demo", "POST", {})[0], 405)
        self.assertEqual(self.pedir("/api/limpar")[0], 405)
        self.assertEqual(self.pedir("/", "PUT", {})[0], 405)

    def test_inspecionar_e_limpar_via_api(self):
        dados = por_nome()["cartaz.png"]
        pacote = {"nome": "cartaz.png",
                  "conteudo_base64": base64.b64encode(dados).decode()}
        codigo, corpo = self.pedir("/api/inspecionar", "POST", pacote)
        self.assertEqual(codigo, 200)
        self.assertGreater(json.loads(corpo)["removiveis"], 0)
        codigo, corpo = self.pedir("/api/limpar", "POST", pacote)
        rel = json.loads(corpo)
        self.assertEqual(codigo, 200)
        self.assertEqual(rel["nome_sugerido"], "cartaz-limpo.png")
        self.assertEqual(rel["depois"]["removiveis"], 0)
        limpo = base64.b64decode(rel["limpo_base64"])
        self.assertNotIn(b"Ana Exemplo", limpo)

    def test_400(self):
        codigo, _ = self.pedir("/api/limpar", "POST",
                               {"nome": "x.jpg", "conteudo_base64": "!!!"})
        self.assertEqual(codigo, 400)
        codigo, _ = self.pedir("/api/limpar", "POST",
                               {"nome": "x.txt",
                                "conteudo_base64": base64.b64encode(
                                    b"texto puro").decode()})
        self.assertEqual(codigo, 400)


if __name__ == "__main__":
    unittest.main()
