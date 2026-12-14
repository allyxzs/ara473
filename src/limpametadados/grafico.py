"""Gráfico SVG determinístico: itens removíveis antes × depois (demo)."""
from xml.sax.saxutils import escape

from .core import SLOGAN, demo


def gerar_svg(rel=None):
    rel = rel or demo()
    arquivos = rel["arquivos"]
    largura, altura = 820, 460
    maximo = max(a["itens_antes"] for a in arquivos) or 1
    base_y, topo_y = 380, 130
    escala = (base_y - topo_y) / maximo
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" '
        f'height="{altura}" viewBox="0 0 {largura} {altura}">',
        '<rect width="820" height="460" fill="#2b1712"/>',
        '<rect x="0" y="396" width="820" height="64" fill="#4a2c1c"/>',
        '<circle cx="748" cy="58" r="30" fill="#a52a1e" opacity="0.85"/>',
        '<circle cx="748" cy="58" r="46" fill="#a52a1e" opacity="0.18"/>',
        '<text x="36" y="52" font-family="Georgia, serif" font-size="27" '
        'fill="#f3e6d3">ARA 473 · LimpaMetadados</text>',
        f'<text x="36" y="80" font-family="Georgia, serif" font-size="16" '
        f'font-style="italic" fill="#d9b48f">{escape(SLOGAN)}</text>',
        '<text x="36" y="108" font-family="Verdana, sans-serif" font-size="13" '
        'fill="#e8d9c4">itens de metadado removíveis por amostra — '
        'antes (vermelho) × depois (creme)</text>',
        # varal
        '<path d="M20 118 Q 410 152 800 118" stroke="#c9a876" stroke-width="2" '
        'fill="none"/>',
    ]
    passo = 760 / len(arquivos)
    for i, a in enumerate(arquivos):
        cx = 50 + passo * i + passo / 2
        for j, (chave, cor) in enumerate((("itens_antes", "#c33b2a"),
                                          ("itens_depois", "#f3e6d3"))):
            valor = a[chave]
            h = max(3, valor * escala)
            x = cx - 44 + j * 46
            partes.append(
                f'<rect x="{x:.0f}" y="{base_y - h:.0f}" width="40" '
                f'height="{h:.0f}" fill="{cor}"/>')
            partes.append(
                f'<text x="{x + 20:.0f}" y="{base_y - h - 8:.0f}" '
                f'text-anchor="middle" font-family="Verdana, sans-serif" '
                f'font-size="15" fill="#f3e6d3">{valor}</text>')
        # pinça sobre o varal
        partes.append(
            f'<rect x="{cx - 5:.0f}" y="122" width="10" height="26" rx="3" '
            f'fill="#d9a441" stroke="#8a5f1d"/>')
        partes.append(
            f'<text x="{cx:.0f}" y="406" text-anchor="middle" '
            f'font-family="Verdana, sans-serif" font-size="13" '
            f'fill="#f3e6d3">{escape(a["nome"])}</text>')
        partes.append(
            f'<text x="{cx:.0f}" y="426" text-anchor="middle" '
            f'font-family="Verdana, sans-serif" font-size="11" '
            f'fill="#d9b48f">{a["bytes_antes"]} → {a["bytes_depois"]} bytes</text>')
    t = rel["totais"]
    partes.append(
        f'<text x="36" y="448" font-family="Verdana, sans-serif" font-size="13" '
        f'fill="#e8d9c4">total: {t["itens_antes"]} → {t["itens_depois"]} itens · '
        f'{t["sensiveis"]} sensíveis · {t["bytes_economizados"]} bytes '
        f'economizados · original intacto</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
