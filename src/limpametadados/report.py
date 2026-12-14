"""Relatórios em texto (pt-BR) do LimpaMetadados."""
from .core import SLOGAN


def _linha_item(item):
    marca = "!" if item["sensivel"] else "·"
    extra = "" if item["removivel"] else "  [mantido]"
    return f"  [{marca}] {item['grupo']} · {item['campo']}: {item['valor']}{extra}"


def texto_inspecao(nome, rel):
    linhas = [f"{nome} — {rel['formato']}, {rel['tamanho']} bytes"]
    est = rel["estrutura"]
    if est.get("dimensoes"):
        linhas.append(f"  dimensões: {est['dimensoes']}")
    if est.get("aviso"):
        linhas.append(f"  aviso: {est['aviso']}")
    linhas.append(f"  metadados: {rel['total']} "
                  f"({rel['removiveis']} removíveis, {rel['sensiveis']} sensíveis)")
    linhas.extend(_linha_item(i) for i in rel["metadados"])
    if not rel["metadados"]:
        linhas.append("  (nenhum metadado encontrado — foto já limpa)")
    return "\n".join(linhas)


def texto_limpeza(nome, nome_saida, antes, depois):
    eco = antes["tamanho"] - depois["tamanho"]
    linhas = [
        texto_inspecao(nome, antes),
        "",
        f"Cópia limpa: {nome_saida} — {depois['tamanho']} bytes "
        f"({eco} bytes a menos; o original não foi tocado)",
        f"  metadados removíveis depois: {depois['removiveis']}",
    ]
    restantes = [i for i in depois["metadados"] if not i["removivel"]]
    linhas.extend(_linha_item(i) for i in restantes)
    return "\n".join(linhas)


def texto_demo(rel):
    t = rel["totais"]
    linhas = [
        "ARA 473 LIMPAMETADADOS — mesa de revelação local",
        SLOGAN,
        "Origem: 4 amostras sintéticas geradas pelo próprio código",
        f"Arquivos: {t['arquivos']} · itens removíveis: "
        f"{t['itens_antes']} → {t['itens_depois']} · sensíveis: {t['sensiveis']}",
        f"Bytes: {t['bytes_antes']} → {t['bytes_depois']} "
        f"({t['bytes_economizados']} economizados; PDF mantém o tamanho)",
        "",
    ]
    for a in rel["arquivos"]:
        linhas.append(
            f"[{a['formato']}] {a['nome']}: {a['itens_antes']} → "
            f"{a['itens_depois']} itens · {a['bytes_antes']} → "
            f"{a['bytes_depois']} bytes · {a['sensiveis']} sensíveis")
        prioridade = {"Coordenadas (decimal)": 0, "Artista": 1, "Autor": 1,
                      "Nº de série do corpo": 2}
        destaques = sorted(
            (i for i in a["antes"]["metadados"] if i["sensivel"]),
            key=lambda i: prioridade.get(i["campo"], 9))[:3]
        for i in destaques:
            linhas.append(f"    ! {i['grupo']} · {i['campo']}: {i['valor']}")
    linhas += ["", "O original nunca é alterado: a limpeza gera uma cópia "
                   "'-limpo' ao lado."]
    return "\n".join(linhas)
