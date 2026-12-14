# Changelog

## 1.0.0 — 2026-12-14

- Lançamento do ARA 473 LimpaMetadados: inspetor e removedor local de
  metadados (JPEG, PNG, GIF, WebP e PDF), só com a biblioteca padrão.
- EXIF/TIFF próprio com GPS em coordenadas decimais; itens sensíveis
  marcados; perfis ICC mantidos de propósito.
- Limpeza sem re-encodar e sem tocar no original (cópia `-limpo`);
  PDF apagado no mesmo tamanho para preservar a xref.
- Mesa de revelação web em 127.0.0.1:4730 (varal com pinças, bandejas,
  luz de segurança) e API JSON com 200/400/404/405.
- CLI `demo`/`inspecionar`/`limpar`/`serve`/`grafico`/`help`, demo
  determinística com 4 amostras sintéticas (55 → 0 itens removíveis).
