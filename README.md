![ARA 473 LimpaMetadados em ação](assets/demo.gif)

# ARA 473 · LimpaMetadados

<img src="assets/logo.svg" width="96" align="right" alt="Foto pendurada por pinça no varal, sob luz de segurança">

**A foto sai do varal sem contar onde esteve.**

Inspetor e removedor de metadados **local e privado**, da família ARA 4xx:
ferramentas de dev que rodam na sua máquina, sem mandar nada pra nuvem.
O LimpaMetadados pendura a foto (ou o documento) no varal da mesa de
revelação, mostra o que os metadados contam — EXIF, GPS, autor, número de
série, comentários, textos escondidos — e revela uma **cópia limpa** ao
lado. O original nunca é alterado, e a imagem nunca é re-encodada: os
pixels saem byte a byte como entraram.

![Mesa de revelação do LimpaMetadados: varal com pinças e as quatro amostras carimbadas LIMPO](assets/print.png)

## O que ele enxerga (e o que remove)

| Formato | Inspeciona | Remove na cópia limpa |
|---|---|---|
| **JPEG** | EXIF completo (IFD0, EXIF, GPS com coordenadas decimais, miniatura), XMP, comentário COM, bloco Photoshop/APP13, APP12 | segmentos APP1, APP12, APP13 e COM |
| **PNG** | textos `tEXt`/`zTXt`/`iTXt`, EXIF (`eXIf`), data `tIME`, CRC de cada chunk | chunks `tEXt`, `zTXt`, `iTXt`, `eXIf`, `tIME` |
| **GIF** | comentários, texto puro, extensões de aplicação (ex.: XMP) | essas extensões (o loop `NETSCAPE2.0` fica) |
| **WebP** | EXIF, XMP, dimensões/animação do VP8X | chunks `EXIF` e `XMP `, com flags do VP8X e tamanho RIFF corrigidos |
| **PDF** | dicionário Info (título, autor, criador, datas…), pacote XMP, `/ID` do trailer | valores apagados **no mesmo tamanho**, para a tabela xref continuar válida |

Itens sensíveis (GPS, autor, número de série, dono da câmera…) vêm marcados
com `!`. Perfis de cor ICC são **mantidos de propósito** — removê-los muda
a cor da foto — e aparecem no relatório como `[mantido]`.

## Demo

Quatro amostras sintéticas geradas pelo próprio código (determinísticas:
nada de relógio, mtime ou git), também em [`exemplo/`](exemplo/):

```console
$ ./bin/ara473 demo
ARA 473 LIMPAMETADADOS — mesa de revelação local
A foto sai do varal sem contar onde esteve.
Origem: 4 amostras sintéticas geradas pelo próprio código
Arquivos: 4 · itens removíveis: 55 → 0 · sensíveis: 23
Bytes: 2878 → 1658 (1220 economizados; PDF mantém o tamanho)

[JPEG] foto-praia.jpg: 19 → 0 itens · 781 → 283 bytes · 9 sensíveis
    ! GPS · Coordenadas (decimal): -23.550500, -46.633333
    ! EXIF · Artista: Ana Exemplo
    ! EXIF · Nº de série do corpo: SN473001
[PNG] cartaz.png: 22 → 0 itens · 730 → 90 bytes · 10 sensíveis
    ! GPS · Coordenadas (decimal): -23.550500, -46.633333
    ! EXIF · Artista: Ana Exemplo
    ! EXIF · Nº de série do corpo: SN473001
[PDF] contrato.pdf: 12 → 0 itens · 1243 → 1243 bytes · 4 sensíveis
    ! Documento · Autor: Ana Exemplo
    ! XMP · Autor: Ana Exemplo
    ! Documento · Título: Contrato de exposicao
[GIF] selo.gif: 2 → 0 itens · 124 → 42 bytes · 0 sensíveis

O original nunca é alterado: a limpeza gera uma cópia '-limpo' ao lado.
```

![Gráfico antes × depois da demo](assets/grafico.svg)

## Como rodar

Só Python 3.10+ (biblioteca padrão, zero dependências):

```console
$ ./bin/ara473 inspecionar exemplo/foto-praia.jpg
foto-praia.jpg — JPEG, 781 bytes
  dimensões: 16×16
  metadados: 19 (19 removíveis, 9 sensíveis)
  [·] EXIF · Fabricante: FotoLab
  [·] EXIF · Modelo: FL-473
  [·] EXIF · Software: Revelador 1.0
  …
  [!] GPS · Coordenadas (decimal): -23.550500, -46.633333
  …

$ ./bin/ara473 limpar exemplo/foto-praia.jpg
… (relatório completo do antes)
Cópia limpa: foto-praia-limpo.jpg — 283 bytes (498 bytes a menos; o original não foi tocado)
  metadados removíveis depois: 0
```

Comandos: `demo`, `inspecionar <arquivo>`, `limpar <arquivo> [-o saída]`,
`serve [--porta 4730]`, `grafico [saida.svg]` e `help`. Acrescente `--json`
a `demo`/`inspecionar`/`limpar` para saída em JSON. A limpeza **recusa**
sobrescrever um arquivo existente e recusa gravar sobre o próprio original.

## Mesa de revelação web + API

```console
$ ./bin/ara473 serve
ARA 473 LimpaMetadados em http://127.0.0.1:4730 (só nesta máquina; Ctrl+C para apagar a luz)
```

A página é a mesa de revelação: parede escura, luz de segurança vermelha,
varal com pinças e fotos, bandejas de revelador/fixador e a folha de papel
com o antes × depois. HTML/CSS/JS desenhados à mão, fontes do sistema,
nenhum CDN — funciona offline. O arquivo escolhido é lido no navegador e
enviado **só** para a API local desta máquina (limite de 25 MB na web; na
CLI não há limite prático).

| Rota | Método | O que faz |
|---|---|---|
| `/` | GET | a mesa de revelação |
| `/api/saude` | GET | `{"ok": true, "agente": "ara473-limpametadados", "porta": 4730}` |
| `/api/demo` | GET | relatório completo da demo (com as cópias limpas em base64) |
| `/api/inspecionar` | POST | `{"nome", "conteudo_base64"}` → relatório de metadados |
| `/api/limpar` | POST | idem → antes, depois, `nome_sugerido` e `limpo_base64` |

Erros em JSON: `400` (JSON/base64 quebrado, formato desconhecido, arquivo
vazio ou grande demais), `404` (rota inexistente) e `405` (método errado
na rota). O servidor escuta **somente** em `127.0.0.1:4730`.

## Como a limpeza funciona (sem re-encodar)

- **JPEG** — parser de segmentos próprio; descarta APP1/APP12/APP13/COM e
  copia o resto (JFIF, ICC, tabelas, scan) byte a byte.
- **PNG** — parser de chunks com conferência de CRC; descarta os chunks de
  texto/EXIF/data e copia os demais intactos.
- **GIF** — percorre cabeçalho, extensões e quadros; descarta comentário,
  texto puro e aplicação (menos o loop da animação).
- **WebP** — descarta `EXIF`/`XMP `, limpa as flags correspondentes no
  VP8X e recalcula o tamanho RIFF.
- **PDF** — apaga os valores do Info, o XMP e o `/ID` trocando bytes por
  espaços/zeros **do mesmo tamanho**: nenhum deslocamento muda, a xref
  segue válida e o arquivo mantém exatamente o mesmo número de bytes.
- **EXIF** — leitor TIFF próprio (little e big endian): IFD0, sub-IFD EXIF,
  GPS (com conversão para coordenadas decimais) e IFD1 da miniatura.

## Testes

```console
$ make test     # 23 testes (unittest, só stdlib)
$ make check    # testes + demo + gráfico conferido byte a byte
```

Os testes geram JPEG/PNG/GIF/PDF/WebP sintéticos com EXIF/texto em memória,
inspecionam, limpam, conferem que os valores somem, que o original não muda
(hash antes/depois na CLI em pasta temporária), que limpar duas vezes é
idempotente, e exercitam a API de verdade (200/400/404/405). O
`assets/grafico.svg` é gerado pelo próprio código e conferido byte a byte
em teste e no CI. `assets/print.png` e `assets/demo.gif` (820×460) saem da
saída real da demo via `python3 tools/make_assets.py` (único lugar que usa
Pillow, e só para gerar os assets).

## Estrutura

```
bin/ara473                     lançador (sem instalar nada)
src/limpametadados/
  core.py                      parsers JPEG/PNG/GIF/WebP/PDF, EXIF, amostras, demo
  report.py                    relatórios em texto (pt-BR)
  grafico.py                   gráfico SVG antes × depois
  web.py                       mesa de revelação (varal, pinças, bandejas)
  server.py                    servidor 127.0.0.1:4730 + API JSON
  cli.py                       demo/inspecionar/limpar/serve/grafico/help
exemplo/                       as 4 amostras sintéticas da demo
assets/                        logo.svg, demo.gif, print.png, grafico.svg
tools/make_assets.py           gera print.png/demo.gif da demo real (Pillow)
tests/test_limpametadados.py   23 testes
```

## Limitações honestas

- **PDF comprimido**: se os metadados estiverem dentro de object streams ou
  xref streams comprimidos (`/ObjStm`, `/XRef`), eles ficam fora do alcance
  — o relatório avisa quando detecta isso. Assinaturas digitais de PDF são
  invalidadas por qualquer edição, inclusive esta.
- **O que a limpeza não apaga**: o conteúdo visível da imagem/documento
  (placas, rostos, texto da página), a miniatura JFIF do APP0, perfis ICC
  (mantidos de propósito) e metadados em formatos não suportados (HEIC,
  TIFF solto, RAW, MP4…). Formato é detectado pelos bytes, não pela extensão.
- **Nome e datas do arquivo** no sistema operacional não são metadados
  internos e não são tocados.
- A web aceita até 25 MB por arquivo; para arquivos maiores, use a CLI.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
