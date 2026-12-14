#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820×460) da saída real da demo.

Cena: mesa de revelação — parede escura, luz de segurança vermelha, varal
com pinças segurando as 4 amostras da demo e bandejas sobre a mesa.
Requer Pillow apenas para gerar os assets (a ferramenta é só stdlib).
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from limpametadados.core import demo  # noqa: E402

RAIZ = os.path.join(os.path.dirname(__file__), "..")
W, H = 820, 460


def fonte(tamanho, negrito=False):
    candidatos = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf" if negrito
        else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if negrito
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for c in candidatos:
        if os.path.exists(c):
            return ImageFont.truetype(c, tamanho)
    return ImageFont.load_default()


def cena_foto(d, x, y, w, h, indice):
    """Mini paisagem de cada amostra, desenhada à mão."""
    if indice == 0:  # praia ao entardecer
        d.rectangle([x, y, x + w, y + h * 0.55], fill=(242, 184, 121))
        d.ellipse([x + w * 0.62, y + h * 0.28, x + w * 0.62 + 26,
                   y + h * 0.28 + 26], fill=(214, 96, 44))
        d.rectangle([x, y + h * 0.55, x + w, y + h * 0.74], fill=(201, 111, 59))
        d.rectangle([x, y + h * 0.74, x + w, y + h], fill=(93, 125, 138))
    elif indice == 1:  # cartaz noturno
        d.rectangle([x, y, x + w, y + h], fill=(49, 67, 92))
        d.ellipse([x + w * 0.66, y + 12, x + w * 0.66 + 24, y + 36],
                  fill=(243, 230, 211))
        for i in range(5):
            d.rectangle([x + 10, y + h - 16 - i * 13, x + w - 26 + (i % 2) * 14,
                         y + h - 10 - i * 13], fill=(232, 163, 61))
    elif indice == 2:  # contrato (papel pautado)
        d.rectangle([x, y, x + w, y + h], fill=(247, 240, 224))
        for i in range(6):
            yy = y + 14 + i * 15
            d.line([x + 12, yy, x + w - 12 - (i % 3) * 18, yy],
                   fill=(150, 130, 105), width=3)
        d.ellipse([x + w - 42, y + h - 40, x + w - 14, y + h - 12],
                  outline=(179, 36, 24), width=3)
    else:  # selo / campo
        d.rectangle([x, y, x + w, y + h * 0.58], fill=(168, 191, 122))
        d.rectangle([x, y + h * 0.58, x + w, y + h], fill=(95, 122, 69))
        d.polygon([(x + w * 0.5, y + h * 0.58), (x + w * 0.42, y + h),
                   (x + w * 0.58, y + h)], fill=(214, 196, 150))


def pinca(d, cx, cy):
    d.rounded_rectangle([cx - 6, cy - 18, cx + 6, cy + 16], 3,
                        fill=(227, 180, 92), outline=(138, 95, 29), width=2)
    d.rectangle([cx - 6, cy - 3, cx + 6, cy + 3], fill=(125, 125, 125))


def cena(rel, reveladas=4, carimbadas=4, final=False):
    img = Image.new("RGB", (W, H), (36, 18, 16))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(0, H, 48):  # tábuas da parede
        d.line([0, y, W, y], fill=(30, 15, 13), width=3)
    # luz de segurança
    d.ellipse([706, 16, 786, 96], fill=(150, 30, 20, 60))
    d.ellipse([722, 28, 772, 78], fill=(179, 36, 24), outline=(23, 10, 8), width=5)
    d.ellipse([736, 40, 754, 56], fill=(255, 140, 110))
    d.text((700, 100), "LUZ DE SEGURANÇA", font=fonte(9, True), fill=(217, 138, 118))
    d.text((36, 26), "ARA 473 · LimpaMetadados", font=fonte(29, True),
           fill=(243, 230, 211))
    d.text((36, 62), "A foto sai do varal sem contar onde esteve.",
           font=fonte(16), fill=(217, 180, 143))
    # varal (catenária aproximada)
    pontos = [(20 + i * 8, 122 + 26 * math.sin(math.pi * i / 97)) for i in range(98)]
    d.line(pontos, fill=(201, 168, 118), width=3)
    # fotos penduradas
    for i, a in enumerate(rel["arquivos"]):
        cx = 118 + i * 196
        topo = 128 + int(22 * math.sin(math.pi * (cx - 20) / 780))
        giro = (-3, 2, -1.5, 3)[i]
        foto = Image.new("RGBA", (168, 208), (0, 0, 0, 0))
        fd = ImageDraw.Draw(foto)
        fd.rectangle([4, 6, 164, 204], fill=(247, 240, 224),
                     outline=(120, 95, 70), width=2)
        if i < reveladas:
            cena_foto(fd, 14, 16, 140, 118, i)
        else:  # ainda no revelador: papel velado
            fd.rectangle([14, 16, 154, 134], fill=(96, 74, 66))
            fd.text((34, 66), "revelando…", font=fonte(13), fill=(230, 210, 190))
        fd.text((84, 142), a["nome"], font=fonte(13, True), fill=(74, 52, 33),
                anchor="ma")
        fd.text((84, 162), f"{a['itens_antes']} → {a['itens_depois']} itens",
                font=fonte(12), fill=(122, 74, 22), anchor="ma")
        fd.text((84, 180), f"{a['bytes_antes']} → {a['bytes_depois']} bytes",
                font=fonte(11), fill=(107, 81, 54), anchor="ma")
        if i < carimbadas:
            selo = Image.new("RGBA", (110, 40), (0, 0, 0, 0))
            sd = ImageDraw.Draw(selo)
            sd.rounded_rectangle([3, 6, 107, 34], 5, outline=(179, 36, 24), width=3)
            sd.text((55, 20), "LIMPO", font=fonte(17, True), fill=(214, 64, 44),
                    anchor="mm")
            foto.alpha_composite(selo.rotate(9, expand=True), (34, 92))
        foto = foto.rotate(giro, expand=True, resample=Image.BICUBIC)
        img.paste(foto, (cx - foto.width // 2, topo), foto)
        pinca(d, cx, topo + 2)
    # mesa + bandejas
    d.rectangle([0, 392, W, H], fill=(74, 44, 28))
    d.rectangle([0, 392, W, 400], fill=(110, 72, 42))
    for x, rotulo in ((36, "REVELADOR"), (300, "FIXADOR"), (564, "LAVAGEM")):
        d.rounded_rectangle([x, 408, x + 220, 446], 8, fill=(46, 42, 40),
                            outline=(23, 20, 15), width=3)
        d.ellipse([x + 14, 416, x + 206, 440], fill=(70, 60, 52))
        d.text((x + 110, 428), rotulo, font=fonte(11, True),
               fill=(190, 170, 145), anchor="mm")
    t = rel["totais"]
    d.text((36, 368), f"demo: {t['itens_antes']} → {t['itens_depois']} itens "
                      f"removíveis · {t['sensiveis']} sensíveis · "
                      f"{t['bytes_antes']} → {t['bytes_depois']} bytes · "
                      f"original intacto",
           font=fonte(14, True), fill=(240, 217, 174))
    if final:
        d.line([36, 390, 560, 390], fill=(232, 163, 61), width=3)
    return img


def main():
    rel = demo()
    pasta = os.path.join(RAIZ, "assets")
    os.makedirs(pasta, exist_ok=True)
    cena(rel).save(os.path.join(pasta, "print.png"))
    quadros = []
    for reveladas in range(5):          # fotos surgem no varal
        quadros.append(cena(rel, reveladas=reveladas, carimbadas=0))
    for carimbadas in range(1, 5):      # carimbo LIMPO uma a uma
        quadros.append(cena(rel, reveladas=4, carimbadas=carimbadas))
    quadros.append(cena(rel, final=True))  # segura o quadro final
    quadros[0].save(os.path.join(pasta, "demo.gif"), save_all=True,
                    append_images=quadros[1:],
                    duration=[450] * 9 + [1600], loop=0)
    print(f"assets gerados: print.png e demo.gif ({len(quadros)} quadros, "
          f"{W}×{H}) a partir da demo real")


if __name__ == "__main__":
    main()
