"""CLI do ARA 473 LimpaMetadados: demo, inspecionar, limpar, serve, grafico."""
import json
import os
import sys

from .core import PORTA, ErroFormato, demo, inspecionar, limpar, nome_limpo
from .grafico import gerar_svg
from .report import texto_demo, texto_inspecao, texto_limpeza

AJUDA = """ARA 473 · LimpaMetadados — mesa de revelação local
A foto sai do varal sem contar onde esteve.

Uso:
  ara473 demo                      demo determinística (4 amostras sintéticas)
  ara473 inspecionar <arquivo>     lista os metadados (EXIF/GPS/texto/…)
  ara473 limpar <arquivo> [-o saída]
                                   gera cópia limpa (padrão: nome-limpo.ext);
                                   o original nunca é alterado nem sobrescrito
  ara473 serve [--porta 4730]      mesa de revelação web em 127.0.0.1
  ara473 grafico [saida.svg]       gráfico SVG antes × depois da demo
  ara473 help                      esta ajuda

Opções: --json (em demo/inspecionar/limpar) imprime JSON.
Formatos: JPEG, PNG, GIF, WebP e PDF. Tudo local, só stdlib do Python.
"""


def _ler(caminho):
    with open(caminho, "rb") as f:
        return f.read()


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    quer_json = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    comando = argv[0] if argv else "help"
    resto = argv[1:]

    try:
        if comando in ("help", "--help", "-h"):
            print(AJUDA)
            return 0
        if comando == "demo":
            rel = demo()
            print(json.dumps(rel, ensure_ascii=False, indent=2)
                  if quer_json else texto_demo(rel))
            return 0
        if comando == "inspecionar":
            if len(resto) != 1:
                print("uso: ara473 inspecionar <arquivo>", file=sys.stderr)
                return 2
            rel = inspecionar(_ler(resto[0]))
            if quer_json:
                rel = dict(rel, nome=os.path.basename(resto[0]))
                print(json.dumps(rel, ensure_ascii=False, indent=2))
            else:
                print(texto_inspecao(os.path.basename(resto[0]), rel))
            return 0
        if comando == "limpar":
            saida = None
            args = []
            i = 0
            while i < len(resto):
                if resto[i] in ("-o", "--saida") and i + 1 < len(resto):
                    saida = resto[i + 1]
                    i += 2
                else:
                    args.append(resto[i])
                    i += 1
            if len(args) != 1:
                print("uso: ara473 limpar <arquivo> [-o saída]", file=sys.stderr)
                return 2
            origem = args[0]
            if saida is None:
                pasta = os.path.dirname(os.path.abspath(origem))
                saida = os.path.join(pasta, nome_limpo(os.path.basename(origem)))
            if os.path.abspath(saida) == os.path.abspath(origem):
                print("recusado: a saída seria o próprio original "
                      "(ele nunca é alterado)", file=sys.stderr)
                return 2
            if os.path.exists(saida):
                print(f"recusado: {saida} já existe (escolha outra com -o)",
                      file=sys.stderr)
                return 2
            limpo, antes, depois = limpar(_ler(origem))
            with open(saida, "xb") as f:
                f.write(limpo)
            if quer_json:
                print(json.dumps({"nome": os.path.basename(origem),
                                  "saida": saida, "antes": antes,
                                  "depois": depois},
                                 ensure_ascii=False, indent=2))
            else:
                print(texto_limpeza(os.path.basename(origem),
                                    os.path.basename(saida), antes, depois))
            return 0
        if comando == "serve":
            porta = PORTA
            if "--porta" in resto:
                porta = int(resto[resto.index("--porta") + 1])
            from .server import servir
            servir(porta)
            return 0
        if comando == "grafico":
            destino = resto[0] if resto else "assets/grafico.svg"
            pasta = os.path.dirname(os.path.abspath(destino))
            os.makedirs(pasta, exist_ok=True)
            with open(destino, "w", encoding="utf-8") as f:
                f.write(gerar_svg())
            print(f"gráfico gravado em {destino}")
            return 0
        print(f"comando desconhecido: {comando}\n\n{AJUDA}", file=sys.stderr)
        return 2
    except FileNotFoundError as e:
        print(f"arquivo não encontrado: {e.filename}", file=sys.stderr)
        return 2
    except ErroFormato as e:
        print(f"não deu para revelar: {e}", file=sys.stderr)
        return 2
    except (ValueError, IndexError):
        print("argumento inválido; veja 'ara473 help'", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
