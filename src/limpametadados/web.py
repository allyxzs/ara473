"""Página da mesa de revelação: varal com pinças, bandejas e luz de segurança.

HTML/CSS/JS desenhados à mão, fontes do sistema, zero CDN — funciona
offline em 127.0.0.1. O arquivo escolhido é lido no navegador e mandado
só para a API local desta mesma máquina.
"""
from .core import SLOGAN


def pagina():
    return """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 473 · LimpaMetadados — mesa de revelação</title>
<style>
  * { box-sizing: border-box; }
  body { margin:0; font-family: Georgia, 'Times New Roman', serif;
         background:#241210; color:#f3e6d3; min-height:100vh;
         background-image: radial-gradient(ellipse 520px 300px at 88% 6%,
                           rgba(190,40,26,.5), transparent 70%),
                           repeating-linear-gradient(0deg,#241210 0 46px,#20100d 46px 48px); }
  .luz { position:absolute; top:18px; right:34px; width:74px; height:74px;
         border-radius:50%; background:radial-gradient(circle at 42% 40%,
         #ff7a5c, #b32418 62%, #6d130c); box-shadow:0 0 70px 26px rgba(200,45,28,.45);
         border:5px solid #170a08; }
  .luz::after { content:"LUZ DE SEGURANÇA"; position:absolute; top:82px; left:50%;
         transform:translateX(-50%); white-space:nowrap; font-family:Verdana,sans-serif;
         font-size:9px; letter-spacing:2px; color:#d98a76; }
  header { padding:34px 48px 0; max-width:1060px; margin:0 auto; position:relative; }
  h1 { margin:0; font-size:40px; font-weight:normal; letter-spacing:.5px; }
  h1 b { color:#e8a33d; font-weight:normal; }
  .slogan { font-style:italic; color:#d9b48f; margin:6px 0 0; font-size:18px; }
  .nota { font-family:Verdana,sans-serif; font-size:12.5px; color:#cbb69b;
          max-width:640px; line-height:1.55; }
  /* ------- varal de fotos ------- */
  .varal { position:relative; max-width:1060px; margin:14px auto 0; height:196px;
           padding:0 30px; }
  .corda { position:absolute; left:10px; right:10px; top:26px; height:60px;
           border-top:3px solid #c9a876; border-radius:50%;
           transform:rotate(-.4deg); }
  .foto { position:absolute; top:34px; width:148px; background:#f7f0e0;
          padding:8px 8px 26px; box-shadow:0 10px 22px rgba(0,0,0,.55);
          color:#4a3421; font-family:Verdana,sans-serif; font-size:10.5px;
          text-align:center; }
  .foto .cena { height:92px; }
  .foto span { display:block; margin-top:7px; }
  .pinca { position:absolute; top:-16px; left:50%; margin-left:-6px; width:12px;
           height:34px; background:linear-gradient(90deg,#e3b45c,#c98f2e 55%,#e3b45c);
           border:1px solid #8a5f1d; border-radius:3px; }
  .pinca::after { content:""; position:absolute; left:1px; right:1px; top:15px;
           height:5px; background:#7d7d7d; border-radius:2px; }
  .f1 { left:4%;  transform:rotate(-3deg); } .f1 .cena {
        background:linear-gradient(#f2b879 0 55%,#c96f3b 55% 72%,#5d7d8a 72%); }
  .f2 { left:27%; transform:rotate(2deg); top:44px; } .f2 .cena {
        background:linear-gradient(#31435c 0 60%,#1d2735 60%),
                   radial-gradient(circle at 70% 30%,#f3e6d3 0 9px,transparent 10px);
        background-blend-mode:screen; }
  .f3 { left:50%; transform:rotate(-1.6deg); top:40px; } .f3 .cena {
        background:repeating-linear-gradient(90deg,#7a4a2b 0 12px,#8f5a35 12px 24px); }
  .f4 { left:73%; transform:rotate(3deg); } .f4 .cena {
        background:linear-gradient(#a8bf7a 0 58%,#5f7a45 58%); }
  .carimbo { position:absolute; right:14px; bottom:34px; transform:rotate(-9deg);
        border:3px solid #b32418; color:#e0523f; padding:3px 10px; border-radius:4px;
        font-family:Verdana,sans-serif; font-weight:bold; font-size:15px;
        letter-spacing:2px; opacity:.92; }
  /* ------- mesa com bandejas ------- */
  .mesa { max-width:1060px; margin:6px auto 44px; padding:26px 34px 30px;
          background:linear-gradient(#5a3a22,#4a2c1c 12%,#54341f);
          border-top:8px solid #6e482a; box-shadow:0 -6px 30px rgba(0,0,0,.5);
          display:grid; grid-template-columns:1fr 1fr; gap:26px; }
  .bandeja { background:#2e2a28; border:3px solid #17140f; border-radius:10px;
             padding:18px 20px 20px; box-shadow:inset 0 0 0 3px #45403a,
             inset 0 -18px 26px rgba(0,0,0,.55); }
  .bandeja h2 { margin:0 0 4px; font-size:19px; font-weight:normal; color:#f0d9ae; }
  .bandeja p { font-family:Verdana,sans-serif; font-size:12px; color:#bfb2a0;
               line-height:1.55; margin:4px 0 14px; }
  .rotulo { font-family:Verdana,sans-serif; font-size:9.5px; letter-spacing:2px;
            color:#9c8d76; text-transform:uppercase; }
  input[type=file] { font-family:Verdana,sans-serif; font-size:12px; color:#e8d9c4;
            width:100%; margin:8px 0 14px; }
  button { font-family:Verdana,sans-serif; font-size:13px; cursor:pointer;
           background:#e8a33d; color:#33200c; border:1px solid #8a5f1d;
           border-radius:5px; padding:9px 16px; margin:0 8px 8px 0; }
  button:hover { background:#f2b65c; }
  button.secundario { background:#3d3833; color:#e8d9c4; border-color:#17140f; }
  button:disabled { opacity:.45; cursor:default; }
  .papel { grid-column:1 / -1; background:#f7f0e0; color:#3c2a18; padding:22px 26px;
           box-shadow:0 12px 26px rgba(0,0,0,.5); transform:rotate(-.3deg);
           display:none; }
  .papel h3 { margin:0 0 2px; font-size:21px; font-weight:normal; }
  .resumo { font-family:Verdana,sans-serif; font-size:12.5px; color:#6b5136;
            margin-bottom:12px; }
  .colunas { display:grid; grid-template-columns:1fr 1fr; gap:24px; }
  .colunas h4 { margin:0 0 8px; font-family:Verdana,sans-serif; font-size:11px;
            letter-spacing:2px; text-transform:uppercase; color:#8a5f1d; }
  ul.itens { list-style:none; margin:0; padding:0; font-family:Verdana,sans-serif;
            font-size:12px; line-height:1.5; max-height:320px; overflow:auto; }
  ul.itens li { padding:5px 8px; border-bottom:1px dotted #c9b48f;
            word-break:break-word; }
  ul.itens li.sensivel { background:#f6ddcf; }
  ul.itens b { color:#7a4a16; font-weight:normal; }
  .vazio { font-style:italic; color:#8a7a5f; }
  #erro { display:none; grid-column:1 / -1; background:#5c1a12; color:#f6cdbf;
          font-family:Verdana,sans-serif; font-size:13px; padding:12px 16px;
          border-radius:6px; }
  footer { max-width:1060px; margin:0 auto; padding:0 48px 34px;
           font-family:Verdana,sans-serif; font-size:11.5px; color:#a08b6e;
           line-height:1.6; }
  @media (max-width:760px){ .mesa,.colunas{grid-template-columns:1fr}
    .f3,.f4{display:none} h1{font-size:30px} }
</style>
</head>
<body>
<div class="luz" aria-hidden="true"></div>
<header>
  <h1>ARA 473 · <b>LimpaMetadados</b></h1>
  <p class="slogan">""" + SLOGAN + """</p>
  <p class="nota">Mesa de revelação local: pendure uma foto ou documento no varal,
  veja o que os metadados contam (EXIF, GPS, autor, comentários) e revele uma
  cópia limpa. JPEG, PNG, GIF, WebP e PDF — tudo nesta máquina, em
  127.0.0.1, sem nuvem. O original nunca é alterado.</p>
</header>

<section class="varal" aria-hidden="true">
  <div class="corda"></div>
  <div class="foto f1"><div class="pinca"></div><div class="cena"></div>
    <span>foto-praia.jpg</span></div>
  <div class="foto f2"><div class="pinca"></div><div class="cena"></div>
    <span>cartaz.png</span></div>
  <div class="foto f3"><div class="pinca"></div><div class="cena"></div>
    <span>contrato.pdf</span></div>
  <div class="foto f4"><div class="pinca"></div><div class="cena"></div>
    <span>selo.gif</span><div class="carimbo">LIMPO</div></div>
</section>

<main class="mesa">
  <section class="bandeja">
    <div class="rotulo">Bandeja 1 · revelador</div>
    <h2>Pendurar no varal</h2>
    <p>Escolha um arquivo do disco. Ele é lido aqui no navegador e enviado
    só para a API local (127.0.0.1) desta ferramenta.</p>
    <input type="file" id="arquivo"
           accept=".jpg,.jpeg,.png,.gif,.webp,.pdf,image/*,application/pdf">
    <button id="btn-inspecionar">Inspecionar metadados</button>
    <button id="btn-demo" class="secundario">Ver a demo (4 amostras)</button>
  </section>
  <section class="bandeja">
    <div class="rotulo">Bandeja 2 · fixador</div>
    <h2>Revelar cópia limpa</h2>
    <p>A limpeza remove EXIF/GPS/XMP/textos sem re-encodar a imagem e sem
    tocar no original: você baixa uma cópia <i>-limpo</i>. Perfis de cor
    ICC são mantidos de propósito.</p>
    <button id="btn-limpar" disabled>Limpar e baixar cópia</button>
    <p id="estado">Nenhum arquivo pendurado ainda.</p>
  </section>
  <div id="erro" role="alert"></div>
  <section class="papel" id="papel">
    <h3 id="papel-titulo">Antes × depois</h3>
    <div class="resumo" id="papel-resumo"></div>
    <div class="colunas">
      <div><h4>Antes — o que ele conta</h4><ul class="itens" id="antes"></ul></div>
      <div><h4>Depois — cópia limpa</h4><ul class="itens" id="depois"></ul></div>
    </div>
  </section>
</main>

<footer>ARA 473 · família ARA 4xx — ferramentas de dev locais e privadas ·
API: GET /api/saude · GET /api/demo · POST /api/inspecionar ·
POST /api/limpar (JSON com <code>nome</code> e <code>conteudo_base64</code>) ·
limite de 25 MB por arquivo nesta página.</footer>

<script>
"use strict";
const $ = id => document.getElementById(id);
let atual = null; // {nome, base64}

function mostrarErro(msg) {
  const e = $("erro"); e.textContent = msg; e.style.display = "block";
}
function limparErro() { $("erro").style.display = "none"; }

function lerArquivo() {
  return new Promise((resolve, reject) => {
    const f = $("arquivo").files[0];
    if (!f) return reject(new Error("Escolha um arquivo primeiro."));
    if (f.size > 25 * 1024 * 1024)
      return reject(new Error("Arquivo acima de 25 MB nesta página; use a CLI."));
    const leitor = new FileReader();
    leitor.onload = () => resolve({ nome: f.name,
      base64: String(leitor.result).split(",", 2)[1] || "" });
    leitor.onerror = () => reject(new Error("Não consegui ler o arquivo."));
    leitor.readAsDataURL(f);
  });
}

async function chamar(rota, corpo) {
  const resp = await fetch(rota, { method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(corpo) });
  const dados = await resp.json().catch(() => ({}));
  if (!resp.ok) throw new Error(dados.erro || ("HTTP " + resp.status));
  return dados;
}

function preencher(ul, itens) {
  ul.innerHTML = "";
  if (!itens.length) {
    const li = document.createElement("li");
    li.className = "vazio";
    li.textContent = "nenhum metadado — foto já limpa";
    ul.appendChild(li); return;
  }
  for (const item of itens) {
    const li = document.createElement("li");
    if (item.sensivel) li.className = "sensivel";
    const b = document.createElement("b");
    b.textContent = (item.sensivel ? "! " : "") + item.grupo + " · " + item.campo + ": ";
    li.appendChild(b);
    li.appendChild(document.createTextNode(item.valor +
      (item.removivel ? "" : "  [mantido]")));
    ul.appendChild(li);
  }
}

function mostrar(titulo, resumo, antes, depois) {
  $("papel").style.display = "block";
  $("papel-titulo").textContent = titulo;
  $("papel-resumo").textContent = resumo;
  preencher($("antes"), antes);
  preencher($("depois"), depois);
}

$("btn-inspecionar").addEventListener("click", async () => {
  limparErro();
  try {
    atual = await lerArquivo();
    const rel = await chamar("/api/inspecionar",
      { nome: atual.nome, conteudo_base64: atual.base64 });
    $("btn-limpar").disabled = false;
    $("estado").textContent = atual.nome + " pendurado no varal: " +
      rel.removiveis + " itens removíveis, " + rel.sensiveis + " sensíveis.";
    mostrar(atual.nome + " — " + rel.formato,
      rel.tamanho + " bytes · " + rel.total + " metadados (" +
      rel.removiveis + " removíveis, " + rel.sensiveis + " sensíveis)",
      rel.metadados, []);
    $("depois").innerHTML = "";
    const li = document.createElement("li"); li.className = "vazio";
    li.textContent = "clique em “Limpar e baixar cópia” para revelar";
    $("depois").appendChild(li);
  } catch (e) { mostrarErro(e.message); }
});

$("btn-limpar").addEventListener("click", async () => {
  limparErro();
  if (!atual) return mostrarErro("Inspecione um arquivo antes de limpar.");
  try {
    const rel = await chamar("/api/limpar",
      { nome: atual.nome, conteudo_base64: atual.base64 });
    mostrar(atual.nome + " → " + rel.nome_sugerido,
      rel.antes.tamanho + " → " + rel.depois.tamanho + " bytes · " +
      rel.antes.removiveis + " → " + rel.depois.removiveis +
      " itens removíveis · original intacto",
      rel.antes.metadados, rel.depois.metadados);
    const bytes = Uint8Array.from(atob(rel.limpo_base64), c => c.charCodeAt(0));
    const url = URL.createObjectURL(new Blob([bytes],
      { type: "application/octet-stream" }));
    const a = document.createElement("a");
    a.href = url; a.download = rel.nome_sugerido; a.click();
    setTimeout(() => URL.revokeObjectURL(url), 4000);
    $("estado").textContent = "Cópia limpa baixada: " + rel.nome_sugerido;
  } catch (e) { mostrarErro(e.message); }
});

$("btn-demo").addEventListener("click", async () => {
  limparErro();
  try {
    const rel = await (await fetch("/api/demo")).json();
    const t = rel.totais;
    const antes = [], depois = [];
    for (const a of rel.arquivos) {
      antes.push({ grupo: a.nome, campo: a.formato,
        valor: a.itens_antes + " itens · " + a.bytes_antes + " bytes",
        sensivel: a.sensiveis > 0, removivel: true });
      for (const i of a.antes.metadados.filter(x => x.sensivel).slice(0, 2))
        antes.push(i);
      depois.push({ grupo: a.nome, campo: a.formato,
        valor: a.itens_depois + " itens · " + a.bytes_depois + " bytes",
        sensivel: false, removivel: true });
    }
    mostrar("Demo — 4 amostras sintéticas",
      t.itens_antes + " → " + t.itens_depois + " itens removíveis · " +
      t.sensiveis + " sensíveis · " + t.bytes_antes + " → " + t.bytes_depois +
      " bytes", antes, depois);
  } catch (e) { mostrarErro(e.message); }
});
</script>
</body>
</html>
"""
