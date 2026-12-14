"""Núcleo do ARA 473 LimpaMetadados.

Inspeciona e remove metadados de JPEG, PNG, GIF, WebP e PDF usando só a
biblioteca padrão do Python. Nada sai da máquina: os parsers leem bytes
locais e a limpeza devolve uma cópia nova — o original nunca é tocado.

Estratégia de limpeza por formato (sem re-encodar imagem nenhuma):
- JPEG: descarta segmentos APP1 (EXIF/XMP), APP12, APP13 (Photoshop) e COM;
  mantém JFIF, ICC (APP2), Adobe (APP14), tabelas e o scan intactos.
- PNG: descarta chunks tEXt, zTXt, iTXt, eXIf e tIME; mantém os demais
  byte a byte (inclusive CRCs).
- GIF: descarta extensões de comentário/texto e de aplicação (exceto
  NETSCAPE2.0, que guarda o loop da animação).
- WebP: descarta chunks EXIF e "XMP ", limpa as flags do VP8X e corrige
  o tamanho RIFF.
- PDF: apaga valores do dicionário Info, o pacote XMP e o /ID trocando os
  bytes por espaços/zeros do MESMO tamanho, para não quebrar a tabela xref.
"""
import base64
import binascii
import re
import struct
import zlib

NOME = "LimpaMetadados"
SLOGAN = "A foto sai do varal sem contar onde esteve."
PORTA = 4730


class ErroFormato(ValueError):
    """Arquivo não reconhecido ou estrutura quebrada demais para confiar."""


# ---------------------------------------------------------------- utilidades

def _item(grupo, campo, valor, sensivel=False, removivel=True):
    return {"grupo": grupo, "campo": campo, "valor": str(valor),
            "sensivel": bool(sensivel), "removivel": bool(removivel)}


def _resumo(formato, dados, itens, estrutura):
    return {
        "formato": formato,
        "tamanho": len(dados),
        "estrutura": estrutura,
        "metadados": itens,
        "total": len(itens),
        "removiveis": sum(1 for i in itens if i["removivel"]),
        "sensiveis": sum(1 for i in itens if i["sensivel"]),
    }


def detectar(dados):
    if dados[:2] == b"\xff\xd8":
        return "JPEG"
    if dados[:8] == b"\x89PNG\r\n\x1a\n":
        return "PNG"
    if dados[:6] in (b"GIF87a", b"GIF89a"):
        return "GIF"
    if dados[:4] == b"RIFF" and dados[8:12] == b"WEBP":
        return "WebP"
    if dados[:5] == b"%PDF-":
        return "PDF"
    raise ErroFormato("formato não reconhecido (esperado JPEG, PNG, GIF, WebP ou PDF)")


# --------------------------------------------------------------------- EXIF

_TAM_TIPO = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8}

_TAGS_IFD0 = {
    0x010E: "Descrição", 0x010F: "Fabricante", 0x0110: "Modelo",
    0x0112: "Orientação", 0x011A: "Resolução X", 0x011B: "Resolução Y",
    0x0128: "Unidade de resolução", 0x0131: "Software", 0x0132: "Data/hora",
    0x013B: "Artista", 0x013E: "Ponto branco", 0x013F: "Cromaticidade",
    0x0211: "YCbCr", 0x0213: "Posicionamento YCbCr", 0x02BC: "XMP (embutido)",
    0x8298: "Copyright", 0x8769: "Ponteiro EXIF", 0x8825: "Ponteiro GPS",
}
_TAGS_EXIF = {
    0x829A: "Tempo de exposição", 0x829D: "Abertura (f/)", 0x8822: "Programa",
    0x8827: "ISO", 0x8833: "Sensibilidade", 0x9000: "Versão EXIF",
    0x9003: "Data/hora original", 0x9004: "Data/hora digitalizada",
    0x9101: "Componentes", 0x9201: "Velocidade do obturador",
    0x9202: "Valor de abertura", 0x9204: "Compensação de exposição",
    0x9207: "Medição", 0x9208: "Fonte de luz", 0x9209: "Flash",
    0x920A: "Distância focal", 0x927C: "MakerNote", 0x9286: "Comentário do usuário",
    0xA000: "FlashPix", 0xA001: "Espaço de cor", 0xA002: "Largura (px)",
    0xA003: "Altura (px)", 0xA217: "Método de leitura", 0xA405: "Focal 35mm",
    0xA430: "Dono da câmera", 0xA431: "Nº de série do corpo",
    0xA432: "Info da lente", 0xA433: "Fabricante da lente",
    0xA434: "Modelo da lente", 0xA435: "Nº de série da lente",
}
_TAGS_GPS = {
    0: "Versão GPS", 1: "Latitude (ref.)", 2: "Latitude", 3: "Longitude (ref.)",
    4: "Longitude", 5: "Altitude (ref.)", 6: "Altitude", 7: "Hora GPS",
    11: "DOP", 16: "Direção da imagem (ref.)", 17: "Direção da imagem",
    29: "Data GPS",
}
_SENSIVEIS = {"Artista", "Copyright", "Dono da câmera", "Nº de série do corpo",
              "Nº de série da lente", "MakerNote", "Comentário do usuário"}


def _valor_tiff(dados, ordem, tipo, contagem, bruto):
    """Decodifica o valor de uma entrada TIFF/EXIF para exibição."""
    tam = _TAM_TIPO.get(tipo, 1) * contagem
    if tam > 4:
        (desloc,) = struct.unpack(ordem + "I", bruto)
        trecho = dados[desloc:desloc + tam]
        if len(trecho) < tam:
            return "(fora do arquivo)"
    else:
        trecho = bruto[:tam]
    try:
        if tipo == 2:  # ASCII
            return trecho.split(b"\x00")[0].decode("utf-8", "replace").strip()
        if tipo in (1, 6, 7):  # BYTE / SBYTE / UNDEFINED
            texto = trecho.split(b"\x00")[0]
            if texto and all(32 <= b < 127 for b in texto):
                return texto.decode("ascii")
            if contagem <= 8:
                return ".".join(str(b) for b in trecho)
            return f"{contagem} bytes binários"
        fmt = {3: "H", 4: "I", 8: "h", 9: "i", 11: "f", 12: "d"}[tipo] \
            if tipo in (3, 4, 8, 9, 11, 12) else None
        if fmt:
            vals = struct.unpack(ordem + fmt * contagem, trecho)
            return ", ".join(str(v) for v in vals)
        if tipo in (5, 10):  # RATIONAL / SRATIONAL
            sinal = "i" if tipo == 10 else "I"
            partes = []
            for i in range(contagem):
                num, den = struct.unpack_from(ordem + sinal * 2, trecho, i * 8)
                partes.append(round(num / den, 6) if den else 0)
            return ", ".join(str(p) for p in partes)
    except (struct.error, ZeroDivisionError):
        return "(ilegível)"
    return "(ilegível)"


def _ler_ifd(dados, ordem, desloc, grupo, tags, itens, visitados):
    """Lê um IFD; devolve (ponteiros, próximo_ifd)."""
    ponteiros = {}
    if desloc in visitados or desloc + 2 > len(dados):
        return ponteiros, 0
    visitados.add(desloc)
    (n,) = struct.unpack_from(ordem + "H", dados, desloc)
    pos = desloc + 2
    for _ in range(n):
        if pos + 12 > len(dados):
            break
        tag, tipo, contagem = struct.unpack_from(ordem + "HHI", dados, pos)
        bruto = dados[pos + 8:pos + 12]
        pos += 12
        nome = tags.get(tag, f"Tag 0x{tag:04X}")
        if tag in (0x8769, 0x8825, 0xA005):  # ponteiros para sub-IFDs
            (ponteiros[tag],) = struct.unpack(ordem + "I", bruto)
            continue
        valor = _valor_tiff(dados, ordem, tipo, contagem, bruto)
        if valor == "":
            continue
        sensivel = grupo == "GPS" or nome in _SENSIVEIS
        itens.append(_item(grupo, nome, valor, sensivel=sensivel))
    proximo = 0
    if pos + 4 <= len(dados):
        (proximo,) = struct.unpack_from(ordem + "I", dados, pos)
    return ponteiros, proximo


def _gps_decimal(itens):
    """Acrescenta latitude/longitude decimais quando o GPS está completo."""
    por_campo = {i["campo"]: i["valor"] for i in itens if i["grupo"] == "GPS"}

    def decimal(chave, ref_chave, negativos):
        try:
            g, m, s = (float(p) for p in por_campo[chave].split(","))
        except (KeyError, ValueError):
            return None
        v = g + m / 60 + s / 3600
        return -v if por_campo.get(ref_chave, "") in negativos else v

    lat = decimal("Latitude", "Latitude (ref.)", ("S",))
    lon = decimal("Longitude", "Longitude (ref.)", ("W", "O"))
    if lat is not None and lon is not None:
        itens.append(_item("GPS", "Coordenadas (decimal)",
                           f"{lat:.6f}, {lon:.6f}", sensivel=True))


def ler_exif(tiff):
    """Lê um bloco TIFF/EXIF e devolve a lista de itens de metadado."""
    itens = []
    if len(tiff) < 8:
        return itens
    ordem = "<" if tiff[:2] == b"II" else ">" if tiff[:2] == b"MM" else None
    if ordem is None:
        return [_item("EXIF", "Bloco EXIF", f"{len(tiff)} bytes (cabeçalho estranho)")]
    magic, ifd0 = struct.unpack_from(ordem + "HI", tiff, 2)
    if magic != 42:
        return [_item("EXIF", "Bloco EXIF", f"{len(tiff)} bytes (magic {magic})")]
    visitados = set()
    ponteiros, proximo = _ler_ifd(tiff, ordem, ifd0, "EXIF", _TAGS_IFD0, itens, visitados)
    if 0x8769 in ponteiros:
        sub, _ = _ler_ifd(tiff, ordem, ponteiros[0x8769], "EXIF", _TAGS_EXIF,
                          itens, visitados)
        if 0xA005 in sub:
            _ler_ifd(tiff, ordem, sub[0xA005], "EXIF", {}, itens, visitados)
    if 0x8825 in ponteiros:
        _ler_ifd(tiff, ordem, ponteiros[0x8825], "GPS", _TAGS_GPS, itens, visitados)
        _gps_decimal(itens)
    if proximo:
        antes = len(itens)
        _ler_ifd(tiff, ordem, proximo, "Miniatura", _TAGS_IFD0, itens, visitados)
        if len(itens) == antes:
            itens.append(_item("Miniatura", "IFD1 presente", "miniatura embutida"))
    return itens


def _itens_xmp(pacote):
    itens = [_item("XMP", "Pacote XMP", f"{len(pacote)} bytes")]
    texto = pacote.decode("utf-8", "replace")
    for rotulo, padrao in (
        ("Título", r"<dc:title>.*?<rdf:li[^>]*>([^<]+)"),
        ("Autor", r"<dc:creator>.*?<rdf:li[^>]*>([^<]+)"),
        ("Descrição", r"<dc:description>.*?<rdf:li[^>]*>([^<]+)"),
        ("Criado em", r'xmp:CreateDate="([^"]+)"'),
        ("Ferramenta", r'xmp:CreatorTool="([^"]+)"'),
        ("Crédito", r"<photoshop:Credit>([^<]+)"),
    ):
        m = re.search(padrao, texto, re.S)
        if m:
            itens.append(_item("XMP", rotulo, m.group(1).strip(),
                               sensivel=rotulo in ("Autor", "Crédito")))
    return itens


# --------------------------------------------------------------------- JPEG

_REMOVER_JPEG = {0xE1, 0xEC, 0xED, 0xFE}  # APP1, APP12, APP13, COM


def _segmentos_jpeg(dados):
    """[(marcador, início, fim)] — o scan (SOS..EOI) é um segmento só."""
    if dados[:2] != b"\xff\xd8":
        raise ErroFormato("JPEG sem SOI")
    segs = [(0xD8, 0, 2)]
    pos = 2
    while pos + 1 < len(dados):
        if dados[pos] != 0xFF:
            raise ErroFormato(f"JPEG: esperado marcador em {pos}")
        marcador = dados[pos + 1]
        while marcador == 0xFF:  # preenchimento
            pos += 1
            marcador = dados[pos + 1]
        if marcador == 0xD9:  # EOI
            segs.append((marcador, pos, pos + 2))
            return segs
        if marcador == 0x01 or 0xD0 <= marcador <= 0xD7:  # sem comprimento
            segs.append((marcador, pos, pos + 2))
            pos += 2
            continue
        if pos + 4 > len(dados):
            raise ErroFormato("JPEG truncado")
        (tam,) = struct.unpack_from(">H", dados, pos + 2)
        fim = pos + 2 + tam
        if fim > len(dados):
            raise ErroFormato("JPEG truncado num segmento")
        if marcador == 0xDA:  # SOS: o resto é o scan até o EOI final
            segs.append((marcador, pos, len(dados)))
            return segs
        segs.append((marcador, pos, fim))
        pos = fim
    raise ErroFormato("JPEG sem EOI")


def _inspecionar_jpeg(dados):
    itens, estrutura = [], {}
    for marcador, ini, fim in _segmentos_jpeg(dados):
        corpo = dados[ini + 4:fim] if fim - ini > 4 else b""
        if marcador == 0xE0 and corpo[:5] == b"JFIF\x00":
            estrutura["jfif"] = f"{corpo[5]}.{corpo[6]:02d}" if len(corpo) > 6 else "?"
        elif marcador == 0xE1 and corpo[:6] == b"Exif\x00\x00":
            itens.extend(ler_exif(corpo[6:]))
        elif marcador == 0xE1 and corpo.startswith(b"http://ns.adobe.com/xap/1.0/\x00"):
            itens.extend(_itens_xmp(corpo[29:]))
        elif marcador == 0xE1:
            itens.append(_item("APP1", "Segmento APP1", f"{len(corpo)} bytes"))
        elif marcador == 0xE2 and corpo.startswith(b"ICC_PROFILE\x00"):
            itens.append(_item("Cor", "Perfil ICC", f"{len(corpo)} bytes (mantido)",
                               removivel=False))
        elif marcador == 0xED:
            itens.append(_item("Photoshop", "Bloco IRB/APP13", f"{len(corpo)} bytes"))
        elif marcador == 0xEC:
            itens.append(_item("APP12", "Segmento APP12", f"{len(corpo)} bytes"))
        elif marcador == 0xFE:
            itens.append(_item("Comentário", "COM",
                               corpo.decode("utf-8", "replace").strip()[:200]))
        elif marcador in (0xC0, 0xC1, 0xC2) and len(corpo) >= 5:
            altura, largura = struct.unpack_from(">HH", corpo, 1)
            estrutura["dimensoes"] = f"{largura}×{altura}"
            estrutura["progressivo"] = marcador == 0xC2
    return _resumo("JPEG", dados, itens, estrutura)


def _limpar_jpeg(dados):
    partes = [dados[ini:fim] for marcador, ini, fim in _segmentos_jpeg(dados)
              if marcador not in _REMOVER_JPEG]
    return b"".join(partes)


# ---------------------------------------------------------------------- PNG

_REMOVER_PNG = {b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME"}


def _chunks_png(dados):
    if dados[:8] != b"\x89PNG\r\n\x1a\n":
        raise ErroFormato("PNG sem assinatura")
    chunks, pos = [], 8
    while pos + 8 <= len(dados):
        (tam,) = struct.unpack_from(">I", dados, pos)
        tipo = dados[pos + 4:pos + 8]
        fim = pos + 12 + tam
        if fim > len(dados):
            raise ErroFormato("PNG truncado num chunk")
        chunks.append((tipo, dados[pos + 8:pos + 8 + tam], dados[pos:fim]))
        pos = fim
        if tipo == b"IEND":
            break
    return chunks


def _inspecionar_png(dados):
    itens, estrutura = [], {}
    for tipo, corpo, bruto in _chunks_png(dados):
        crc_ok = struct.unpack(">I", bruto[-4:])[0] == binascii.crc32(bruto[4:-4]) & 0xFFFFFFFF
        if not crc_ok:
            itens.append(_item("PNG", f"CRC inválido em {tipo.decode('latin1')}",
                               "chunk possivelmente corrompido", removivel=False))
        if tipo == b"IHDR" and len(corpo) >= 10:
            largura, altura = struct.unpack_from(">II", corpo)
            estrutura["dimensoes"] = f"{largura}×{altura}"
            estrutura["profundidade"] = corpo[8]
            estrutura["tipo_cor"] = corpo[9]
        elif tipo == b"tEXt" and b"\x00" in corpo:
            chave, valor = corpo.split(b"\x00", 1)
            itens.append(_item("Texto", chave.decode("latin1"),
                               valor.decode("latin1")[:200],
                               sensivel=chave.lower() in (b"author", b"autor")))
        elif tipo == b"zTXt" and b"\x00" in corpo:
            chave, resto = corpo.split(b"\x00", 1)
            try:
                valor = zlib.decompress(resto[1:]).decode("latin1")
            except zlib.error:
                valor = "(zTXt ilegível)"
            itens.append(_item("Texto", chave.decode("latin1"), valor[:200]))
        elif tipo == b"iTXt" and b"\x00" in corpo:
            chave, resto = corpo.split(b"\x00", 1)
            try:
                comprimido = resto[0]
                resto = resto[2:]
                _idioma, resto = resto.split(b"\x00", 1)
                _traduzido, texto = resto.split(b"\x00", 1)
                if comprimido:
                    texto = zlib.decompress(texto)
                valor = texto.decode("utf-8", "replace")
            except (IndexError, ValueError, zlib.error):
                valor = "(iTXt ilegível)"
            itens.append(_item("Texto", chave.decode("latin1"), valor[:200]))
        elif tipo == b"eXIf":
            itens.extend(ler_exif(corpo))
        elif tipo == b"tIME" and len(corpo) == 7:
            ano, mes, dia, hora, minuto, seg = struct.unpack(">HBBBBB", corpo)
            itens.append(_item("PNG", "Modificado em (tIME)",
                               f"{ano:04d}-{mes:02d}-{dia:02d} {hora:02d}:{minuto:02d}:{seg:02d}"))
        elif tipo == b"iCCP":
            nome = corpo.split(b"\x00")[0].decode("latin1")
            itens.append(_item("Cor", "Perfil ICC", f"{nome or 'sem nome'} (mantido)",
                               removivel=False))
    return _resumo("PNG", dados, itens, estrutura)


def _limpar_png(dados):
    return dados[:8] + b"".join(bruto for tipo, _c, bruto in _chunks_png(dados)
                                 if tipo not in _REMOVER_PNG)


# ---------------------------------------------------------------------- GIF

def _blocos_gif(dados):
    """[(tipo, início, fim, detalhe)] cobrindo o arquivo inteiro."""
    if dados[:6] not in (b"GIF87a", b"GIF89a") or len(dados) < 13:
        raise ErroFormato("GIF sem cabeçalho")
    blocos = [("cabecalho", 0, 13, dados[:6].decode())]
    pos = 13
    if dados[10] & 0x80:  # tabela global de cores
        tam = 3 * 2 ** ((dados[10] & 0x07) + 1)
        blocos.append(("paleta", pos, pos + tam, ""))
        pos += tam

    def sub_blocos(p):
        while p < len(dados):
            n = dados[p]
            p += 1
            if n == 0:
                return p
            p += n
        raise ErroFormato("GIF truncado nos sub-blocos")

    while pos < len(dados):
        marca = dados[pos]
        if marca == 0x3B:
            blocos.append(("fim", pos, pos + 1, ""))
            return blocos
        if marca == 0x21:  # extensão
            if pos + 2 > len(dados):
                raise ErroFormato("GIF truncado numa extensão")
            rotulo = dados[pos + 1]
            fim = sub_blocos(pos + 2)
            detalhe = ""
            if rotulo == 0xFF and dados[pos + 2] >= 11:
                detalhe = dados[pos + 3:pos + 14].decode("latin1")
            blocos.append((f"ext:{rotulo:02X}", pos, fim, detalhe))
            pos = fim
        elif marca == 0x2C:  # imagem
            if pos + 10 > len(dados):
                raise ErroFormato("GIF truncado numa imagem")
            fim = pos + 10
            if dados[pos + 9] & 0x80:
                fim += 3 * 2 ** ((dados[pos + 9] & 0x07) + 1)
            fim = sub_blocos(fim + 1)  # +1 = tamanho mínimo do LZW
            blocos.append(("imagem", pos, fim, ""))
            pos = fim
        else:
            raise ErroFormato(f"GIF: bloco estranho 0x{marca:02X} em {pos}")
    raise ErroFormato("GIF sem trailer")


def _texto_sub_blocos(dados, ini, fim):
    partes, pos = [], ini
    while pos < fim:
        n = dados[pos]
        pos += 1
        if n == 0:
            break
        partes.append(dados[pos:pos + n])
        pos += n
    return b"".join(partes)


def _inspecionar_gif(dados):
    itens = []
    largura, altura = struct.unpack_from("<HH", dados, 6)
    estrutura = {"dimensoes": f"{largura}×{altura}", "quadros": 0}
    for tipo, ini, fim, detalhe in _blocos_gif(dados):
        if tipo == "imagem":
            estrutura["quadros"] += 1
        elif tipo == "ext:FE":
            texto = _texto_sub_blocos(dados, ini + 2, fim)
            itens.append(_item("Comentário", "GIF comment",
                               texto.decode("utf-8", "replace").strip()[:200]))
        elif tipo == "ext:01":
            itens.append(_item("Texto", "Plain Text (GIF)", f"{fim - ini} bytes"))
        elif tipo == "ext:FF" and detalhe not in ("NETSCAPE2.0", "ANIMEXTS1.0"):
            corpo = _texto_sub_blocos(dados, ini + 2, fim)
            itens.append(_item("Aplicação", detalhe.strip() or "APP",
                               f"{len(corpo)} bytes"))
        elif tipo == "ext:FF":
            itens.append(_item("Animação", detalhe, "loop (mantido)", removivel=False))
    return _resumo("GIF", dados, itens, estrutura)


def _limpar_gif(dados):
    partes = []
    for tipo, ini, fim, detalhe in _blocos_gif(dados):
        if tipo in ("ext:FE", "ext:01"):
            continue
        if tipo == "ext:FF" and detalhe not in ("NETSCAPE2.0", "ANIMEXTS1.0"):
            continue
        partes.append(dados[ini:fim])
    return b"".join(partes)


# --------------------------------------------------------------------- WebP

def _chunks_webp(dados):
    if dados[:4] != b"RIFF" or dados[8:12] != b"WEBP":
        raise ErroFormato("WebP sem RIFF/WEBP")
    chunks, pos = [], 12
    while pos + 8 <= len(dados):
        tipo = dados[pos:pos + 4]
        (tam,) = struct.unpack_from("<I", dados, pos + 4)
        fim = pos + 8 + tam + (tam % 2)
        if fim > len(dados):
            raise ErroFormato("WebP truncado num chunk")
        chunks.append((tipo, dados[pos + 8:pos + 8 + tam], pos, fim))
        pos = fim
    return chunks


def _inspecionar_webp(dados):
    itens, estrutura = [], {}
    for tipo, corpo, _ini, _fim in _chunks_webp(dados):
        if tipo == b"VP8X" and len(corpo) >= 10:
            largura = int.from_bytes(corpo[4:7], "little") + 1
            altura = int.from_bytes(corpo[7:10], "little") + 1
            estrutura["dimensoes"] = f"{largura}×{altura}"
            estrutura["animado"] = bool(corpo[0] & 0x02)
        elif tipo == b"EXIF":
            itens.extend(ler_exif(corpo))
        elif tipo == b"XMP ":
            itens.extend(_itens_xmp(corpo))
        elif tipo == b"ICCP":
            itens.append(_item("Cor", "Perfil ICC", f"{len(corpo)} bytes (mantido)",
                               removivel=False))
    return _resumo("WebP", dados, itens, estrutura)


def _limpar_webp(dados):
    partes = []
    for tipo, corpo, ini, fim in _chunks_webp(dados):
        if tipo in (b"EXIF", b"XMP "):
            continue
        bruto = bytearray(dados[ini:fim])
        if tipo == b"VP8X" and len(corpo) >= 1:
            bruto[8] &= ~0x0C  # apaga as flags EXIF (0x08) e XMP (0x04)
        partes.append(bytes(bruto))
    corpo = b"WEBP" + b"".join(partes)
    return b"RIFF" + struct.pack("<I", len(corpo)) + corpo


# ---------------------------------------------------------------------- PDF

_CHAVES_PDF = ("Title", "Author", "Creator", "Producer", "Subject", "Keywords",
               "CreationDate", "ModDate")
_ROTULOS_PDF = {"Title": "Título", "Author": "Autor", "Creator": "Criado com",
                "Producer": "Gerado por", "Subject": "Assunto",
                "Keywords": "Palavras-chave", "CreationDate": "Criado em",
                "ModDate": "Modificado em"}
_RE_INFO = re.compile(
    rb"/(" + b"|".join(k.encode() for k in _CHAVES_PDF) +
    rb")\s*(\((?:\\.|[^()\\])*\)|<[0-9A-Fa-f\s]*>)")
_RE_XMP = re.compile(rb"<x:xmpmeta.*?</x:xmpmeta>", re.S)
_RE_ID = re.compile(rb"/ID\s*\[\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*\]")


def _decodificar_pdf(bruto):
    if bruto.startswith(b"<"):
        hexo = re.sub(rb"\s", b"", bruto[1:-1])
        if len(hexo) % 2:
            hexo += b"0"
        try:
            dados = bytes.fromhex(hexo.decode())
        except ValueError:
            return ""
    else:
        dados = bruto[1:-1]
        dados = re.sub(rb"\\([nrtbf()\\])",
                       lambda m: {b"n": b"\n", b"r": b"\r", b"t": b"\t",
                                  b"b": b"\b", b"f": b"\f"}.get(m.group(1), m.group(1)),
                       dados)
    if dados.startswith(b"\xfe\xff"):
        return dados[2:].decode("utf-16-be", "replace").strip()
    return dados.decode("latin1").strip()


def _inspecionar_pdf(dados):
    itens = []
    versao = dados[5:8].decode("latin1")
    paginas = len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", dados))
    estrutura = {"versao": versao, "paginas_aproximadas": paginas}
    vistos = set()
    for m in _RE_INFO.finditer(dados):
        chave = m.group(1).decode()
        valor = _decodificar_pdf(m.group(2))
        if not valor or (chave, valor) in vistos:
            continue
        vistos.add((chave, valor))
        itens.append(_item("Documento", _ROTULOS_PDF[chave], valor[:200],
                           sensivel=chave in ("Author", "Title")))
    for m in _RE_XMP.finditer(dados):
        itens.extend(_itens_xmp(m.group(0)))
    m = _RE_ID.search(dados)
    if m and set(m.group(1).decode()) != {"0"}:
        itens.append(_item("Documento", "ID do arquivo (trailer)",
                           m.group(1).decode()[:32] + "…", sensivel=True))
    if b"/ObjStm" in dados or b"/XRef" in dados:
        estrutura["aviso"] = ("PDF com object streams/xref comprimido: parte dos "
                              "metadados pode estar comprimida e fora do alcance")
    return _resumo("PDF", dados, itens, estrutura)


def _limpar_pdf(dados):
    """Apaga valores mantendo o tamanho exato (xref continua válida)."""
    saida = bytearray(dados)

    def apagar(ini, fim, preenchimento=b" "):
        for i in range(ini, fim):
            saida[i] = preenchimento[0]

    for m in _RE_INFO.finditer(dados):
        ini, fim = m.span(2)
        if dados[ini:ini + 1] == b"(":
            apagar(ini + 1, fim - 1)          # "(   )" — string vazia
        else:
            apagar(ini + 1, fim - 1)          # "<   >" — hex vazio
    for m in _RE_XMP.finditer(dados):
        apagar(m.start(), m.end())
    for m in _RE_ID.finditer(dados):
        apagar(m.start(1), m.end(1), b"0")
        apagar(m.start(2), m.end(2), b"0")
    return bytes(saida)


# ------------------------------------------------------------------ fachada

_INSPECIONAR = {"JPEG": _inspecionar_jpeg, "PNG": _inspecionar_png,
                "GIF": _inspecionar_gif, "WebP": _inspecionar_webp,
                "PDF": _inspecionar_pdf}
_LIMPAR = {"JPEG": _limpar_jpeg, "PNG": _limpar_png, "GIF": _limpar_gif,
           "WebP": _limpar_webp, "PDF": _limpar_pdf}


def inspecionar(dados):
    """Relatório de metadados de um arquivo em bytes (sem tocar em disco)."""
    if not dados:
        raise ErroFormato("arquivo vazio")
    return _INSPECIONAR[detectar(dados)](dados)


def limpar(dados):
    """Devolve (cópia_limpa, antes, depois). O original nunca é alterado."""
    antes = inspecionar(dados)
    limpo = _LIMPAR[antes["formato"]](dados)
    depois = inspecionar(limpo)
    return limpo, antes, depois


def nome_limpo(nome):
    """'foto.jpg' -> 'foto-limpo.jpg' (sem caminho, só o nome)."""
    base = nome.replace("\\", "/").rsplit("/", 1)[-1] or "arquivo"
    if "." in base[1:]:
        tronco, ext = base.rsplit(".", 1)
        return f"{tronco}-limpo.{ext}"
    return base + "-limpo"


# ------------------------------------------------------- amostras sintéticas
# Geradas pelo próprio código (determinísticas, sem depender de relógio,
# mtime ou git): a demo e os testes usam exatamente estes bytes.

def _tiff_exemplo():
    """TIFF little-endian com IFD0 + EXIF + GPS (valores fictícios)."""
    # entradas: (tag, tipo, valor) — tipo 2=ASCII, 3=SHORT, 5=RATIONAL
    ifd0 = [(0x010F, 2, b"FotoLab\x00"), (0x0110, 2, b"FL-473\x00"),
            (0x0131, 2, b"Revelador 1.0\x00"),
            (0x0132, 2, b"2026:12:14 20:03:00\x00"),
            (0x013B, 2, b"Ana Exemplo\x00")]
    exif = [(0x829A, 5, [(1, 125)]), (0x829D, 5, [(28, 10)]),
            (0x8827, 3, [200]), (0x9003, 2, b"2026:12:14 19:58:41\x00"),
            (0xA431, 2, b"SN473001\x00")]
    gps = [(0, 1, [2, 3, 0, 0]), (1, 2, b"S\x00"),
           (2, 5, [(23, 1), (33, 1), (18, 10)]), (3, 2, b"W\x00"),
           (4, 5, [(46, 1), (38, 1), (0, 1)]), (6, 5, [(760, 1)])]

    def tamanho(entradas):
        return 2 + 12 * (len(entradas) + 0) + 4

    # IFD0 ganha 2 ponteiros (EXIF e GPS)
    off_ifd0 = 8
    off_exif = off_ifd0 + tamanho(ifd0) + 24
    off_gps = off_exif + tamanho(exif)
    off_dados = off_gps + tamanho(gps)

    extras = bytearray()

    def codificar(entradas, ponteiros=()):
        corpo = bytearray(struct.pack("<H", len(entradas) + len(ponteiros)))
        for tag, tipo, valor in entradas:
            if tipo == 2:
                bruto, contagem = valor, len(valor)
            elif tipo == 3:
                bruto = struct.pack("<" + "H" * len(valor), *valor)
                contagem = len(valor)
            elif tipo == 1:
                bruto, contagem = bytes(valor), len(valor)
            else:  # RATIONAL
                bruto = b"".join(struct.pack("<II", n, d) for n, d in valor)
                contagem = len(valor)
            if len(bruto) <= 4:
                campo = bruto.ljust(4, b"\x00")
            else:
                campo = struct.pack("<I", off_dados + len(extras))
                extras.extend(bruto)
                if len(extras) % 2:
                    extras.append(0)
            corpo += struct.pack("<HHI", tag, tipo, contagem) + campo
        for tag, destino in ponteiros:
            corpo += struct.pack("<HHII", tag, 4, 1, destino)
        corpo += struct.pack("<I", 0)
        return bytes(corpo)

    cabecalho = b"II" + struct.pack("<HI", 42, off_ifd0)
    return (cabecalho
            + codificar(ifd0, [(0x8769, off_exif), (0x8825, off_gps)])
            + codificar(exif) + codificar(gps) + bytes(extras))


_JPEG_1X1 = base64.b64decode(
    "/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////"
    "2wBDAf//////////////////////////////////////////////////////////////////////////////////////wAARCAAQABADAREAAhEBAxEB"
    "/8QAFAABAAAAAAAAAAAAAAAAAAAACf/EABQQAQAAAAAAAAAAAAAAAAAAAAD/xAAUAQEAAAAAAAAAAAAAAAAAAAAA/8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/"
    "aAAwDAQACEQMRAD8AvwH/2Q==")
_GIF_1X1 = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")


def _segmento(marcador, corpo):
    return b"\xff" + bytes([marcador]) + struct.pack(">H", len(corpo) + 2) + corpo


def _amostra_jpeg():
    exif = _segmento(0xE1, b"Exif\x00\x00" + _tiff_exemplo())
    comentario = _segmento(0xFE, "praia ao entardecer — nao compartilhar o local".encode())
    photoshop = _segmento(0xED, b"Photoshop 3.0\x008BIM\x04\x04\x00\x00\x00\x00\x00\x00")
    return _JPEG_1X1[:2] + exif + comentario + photoshop + _JPEG_1X1[2:]


def _chunk_png(tipo, corpo):
    return (struct.pack(">I", len(corpo)) + tipo + corpo
            + struct.pack(">I", binascii.crc32(tipo + corpo) & 0xFFFFFFFF))


def _amostra_png():
    largura, altura = 8, 6
    linhas = b"".join(b"\x00" + bytes((214, 120, 64)) * largura for _ in range(altura))
    ihdr = struct.pack(">IIBBBBB", largura, altura, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + _chunk_png(b"IHDR", ihdr)
            + _chunk_png(b"gAMA", struct.pack(">I", 45455))
            + _chunk_png(b"tEXt", b"Author\x00Ana Exemplo")
            + _chunk_png(b"tEXt", b"Description\x00cartaz da exposicao de dezembro")
            + _chunk_png(b"zTXt", b"Comment\x00\x00" + zlib.compress(
                "gerado no estúdio da Rua das Pinças, 473".encode("latin1")))
            + _chunk_png(b"iTXt", "Title\x00\x00\x00\x00\x00Cartaz — Varal de dezembro"
                         .encode("utf-8"))
            + _chunk_png(b"eXIf", _tiff_exemplo())
            + _chunk_png(b"tIME", struct.pack(">HBBBBB", 2026, 12, 14, 20, 3, 0))
            + _chunk_png(b"IDAT", zlib.compress(linhas))
            + _chunk_png(b"IEND", b""))


def _amostra_gif():
    def sub(dados):
        partes = [dados[i:i + 255] for i in range(0, len(dados), 255)] or [b""]
        return b"".join(bytes([len(p)]) + p for p in partes) + b"\x00"

    comentario = b"\x21\xfe" + sub(b"feito por Ana Exemplo no estudio")
    app = b"\x21\xff\x0bXMP DataXMP" + sub(b"<x:xmpmeta>segredo</x:xmpmeta>")
    return _GIF_1X1[:-1] + comentario + app + b"\x3b"


def _amostra_pdf():
    xmp = (b'<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF '
           b'xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
           b'<rdf:Description xmlns:dc="http://purl.org/dc/elements/1.1/" '
           b'xmlns:xmp="http://ns.adobe.com/xap/1.0/" '
           b'xmp:CreatorTool="Revelador 1.0">'
           b'<dc:title><rdf:Alt><rdf:li xml:lang="x-default">Contrato de '
           b'exposicao</rdf:li></rdf:Alt></dc:title>'
           b'<dc:creator><rdf:Seq><rdf:li>Ana Exemplo</rdf:li></rdf:Seq>'
           b'</dc:creator></rdf:Description></rdf:RDF></x:xmpmeta>')
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R /Metadata 5 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] >>",
        (b"<< /Title (Contrato de exposicao) /Author (Ana Exemplo) "
         b"/Creator (Revelador 1.0) /Producer (FotoLab PDF) "
         b"/Keywords (exposicao, varal, dezembro) "
         b"/CreationDate (D:20261214200300-03'00') "
         b"/ModDate (D:20261214201000-03'00') >>"),
        b"<< /Type /Metadata /Subtype /XML /Length " + str(len(xmp)).encode()
        + b" >>\nstream\n" + xmp + b"\nendstream",
    ]
    saida = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n")
    deslocamentos = []
    for i, corpo in enumerate(objetos, 1):
        deslocamentos.append(len(saida))
        saida += f"{i} 0 obj\n".encode() + corpo + b"\nendobj\n"
    xref = len(saida)
    saida += f"xref\n0 {len(objetos) + 1}\n".encode()
    saida += b"0000000000 65535 f \n"
    for d in deslocamentos:
        saida += f"{d:010d} 00000 n \n".encode()
    saida += (f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R /Info 4 0 R "
              f"/ID [<4730AA11BB22CC33DD44EE55FF667788> "
              f"<4730AA11BB22CC33DD44EE55FF667788>] >>\n"
              f"startxref\n{xref}\n%%EOF\n").encode()
    return bytes(saida)


def amostras():
    """[(nome, bytes)] — os quatro arquivos sintéticos da demo."""
    return [("foto-praia.jpg", _amostra_jpeg()),
            ("cartaz.png", _amostra_png()),
            ("contrato.pdf", _amostra_pdf()),
            ("selo.gif", _amostra_gif())]


def demo():
    """Inspeciona e limpa as amostras; relatório determinístico."""
    arquivos = []
    for nome, dados in amostras():
        limpo, antes, depois = limpar(dados)
        arquivos.append({
            "nome": nome,
            "formato": antes["formato"],
            "bytes_antes": antes["tamanho"],
            "bytes_depois": depois["tamanho"],
            "bytes_economizados": antes["tamanho"] - depois["tamanho"],
            "itens_antes": antes["removiveis"],
            "itens_depois": depois["removiveis"],
            "sensiveis": antes["sensiveis"],
            "antes": antes,
            "depois": depois,
            "limpo_base64": base64.b64encode(limpo).decode(),
        })
    return {
        "agente": "ara473-limpametadados",
        "slogan": SLOGAN,
        "arquivos": arquivos,
        "totais": {
            "arquivos": len(arquivos),
            "itens_antes": sum(a["itens_antes"] for a in arquivos),
            "itens_depois": sum(a["itens_depois"] for a in arquivos),
            "sensiveis": sum(a["sensiveis"] for a in arquivos),
            "bytes_antes": sum(a["bytes_antes"] for a in arquivos),
            "bytes_depois": sum(a["bytes_depois"] for a in arquivos),
            "bytes_economizados": sum(a["bytes_economizados"] for a in arquivos),
        },
    }
