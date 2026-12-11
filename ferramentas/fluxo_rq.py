"""Fluxo "Recebimento de material Quarentena" (versão nova): página do fluxo com todas as telas, grupo no menu Dev/QA e lista de erros do fluxo.

Fonte única: homologacao/versao-nova/fluxos/recebimento-quarentena-manual-e-passo-a-passo.md (uma seção "## Tela N · Nome" por tela)
e execucao/2026-12-10-recebimento-quarentena/resultado.md. Só lê; nada é digitado aqui.
Saídas: fluxo-recebimento-quarentena.html e imagens em documentacao/img/fluxos/recebimento-quarentena/."""
import html
import re
import shutil
from pathlib import Path

import higiene

E = html.escape
NOME = "Recebimento de material Quarentena"
PAGINA = "fluxo-recebimento-quarentena.html"
MANUAL = "versao-nova/fluxos/recebimento-quarentena-manual-e-passo-a-passo.md"
EXEC = "versao-nova/fluxos/execucao/2026-12-10-recebimento-quarentena"
EXEC2 = "versao-nova/fluxos/execucao/2026-12-10-recebimento-quarentena-rodada-2"
IMG_DIR = "documentacao/img/fluxos/recebimento-quarentena"
WORD = "versao-nova/fluxos/LabMedSys - Fluxo Recebimento de Material em Quarentena - Manual e Passo a Passo.docx"
FLUXOGRAMA = "versao-nova/fluxos/recebimento-quarentena-ponta-a-ponta-fluxograma.png"
ID = re.compile(r"DV-[A-Z]+-N-\d+")
CSS = """
.fx{max-width:1100px;margin:0 auto;padding:1.5rem 1.25rem}
.fx-tela{border:1px solid var(--borda,#d9dee6);border-radius:12px;margin:.8rem 0}
.fx-tela>summary{cursor:pointer;padding:.8rem 1rem;font-weight:700;list-style:none}
.fx-tela>summary small{font-weight:500;opacity:.8;margin-left:.5rem}
.fx-in{padding:0 1rem 1rem}
.fx-in img{max-width:100%;border:1px solid var(--borda,#d9dee6);border-radius:8px;margin:.5rem 0}
.fx-trava{border-left:6px solid #7a1020}
.fx-falha{border-left:6px solid #b3261e}
.fx-passa{border-left:6px solid #1b7f3b}
.fx-bloq{border-left:6px solid #5b6472}
.fx-nt{border-left:6px solid #8a94a6}
.fx-sel{display:inline-block;padding:.05rem .55rem;border-radius:999px;color:#fff;font-size:.78rem;font-weight:700;margin-right:.4rem}
.fx-sel.trava{background:#7a1020}.fx-sel.falha{background:#b3261e}.fx-sel.passa{background:#1b7f3b}.fx-sel.bloq{background:#5b6472}.fx-sel.nt{background:#6b7a99}
.fx-fase{margin:1.4rem 0 .3rem;font-size:1.2rem}
.fx-tab{width:100%;border-collapse:collapse;font-size:.92rem;margin:.5rem 0 1rem}
.fx-tab th,.fx-tab td{padding:.4rem .55rem;border-bottom:1px solid var(--borda,#d9dee6);text-align:left;vertical-align:top}
"""


def _nome_img(i):
    """Nome da captura no portal: as da rodada 2 levam o prefixo r2- (os nomes se repetem entre as rodadas)."""
    return ("r2-" if "rodada-2" in i else "") + Path(i).name


def _origem_img(hom, i):
    return Path(hom) / EXEC2 / "evidencias" / Path(i).name if "rodada-2" in i else Path(hom) / EXEC / "evidencias" / Path(i).name


def _ler(hom):
    p = Path(hom) / MANUAL
    if not p.exists():
        return None
    t = p.read_text(encoding="utf-8")
    pre = t.split("\n# A. ")[0] if "\n# A. " in t else ""
    telas, fase = [], ""
    for bloco in re.split(r"^(?=#{1,2} )", t, flags=re.M):
        if re.match(r"# [A-G]\. ", bloco):
            fase = bloco.split("\n", 1)[0][2:].strip()
        m = re.match(r"## Tela (\d+) · (.+)", bloco)
        if not m:
            continue
        campos = {}
        for k in ("O que fazer", "O que deve acontecer", "O que acontece hoje", "Ficha", "O que registrar no teste"):
            x = re.search(r"\*\*%s:\*\* (.*)" % re.escape(k), bloco)
            campos[k] = x.group(1).strip() if x else ""
        cab = re.search(r"\*\*Módulo:\*\* (.*?) · \*\*Quem faz:\*\* (.*?) · \*\*Casos:\*\* (.*)", bloco)
        telas.append(dict(n=int(m.group(1)), nome=m.group(2).strip(), fase=fase, modulo=cab.group(1) if cab else "", quem=cab.group(2) if cab else "",
                          casos=cab.group(3).strip() if cab else "", c=campos, imgs=re.findall(r"\]\(([^)]*evidencias/[^)]+\.png)\)", bloco)))
    res = {}
    for linha in t.split("# Resultado do passo a passo")[-1].splitlines():
        c = [x.strip() for x in linha.strip().strip("|").split("|")]
        m = re.match(r"(\d+) ·", c[0]) if c else None
        if m and len(c) >= 3:
            res[int(m.group(1))] = (c[3] if len(c) > 3 and c[3] else c[2])
    for x in telas:
        x["res"] = res.get(x["n"], "")
    return dict(pre=pre, telas=telas, texto=t)


def _classe(res, hoje):
    if "trava aqui" in hoje:
        return "trava", "Trava o fluxo"
    r = res.lower()
    if r.startswith("passa"):
        return "passa", "Funciona"
    if r.startswith("bloq"):
        return "bloq", "Bloqueada no teste"
    if r.startswith("não testad") or r.startswith("nao testad"):
        return "nt", "Ainda não testada"
    return "falha", "Com falhas"


def ids(hom):
    """Todas as fichas de defeito citadas pelo fluxo (manual, resultado da execução, pedido de correção)."""
    achados = set()
    for rel in (MANUAL, EXEC + "/resultado.md", EXEC2 + "/resultado.md", "versao-nova/PEDIDO-DE-CORRECAO-FLUXO-RECEBIMENTO-QUARENTENA.md"):
        p = Path(hom) / rel
        if p.exists():
            achados.update(ID.findall(p.read_text(encoding="utf-8")))
    return achados


def ids_ou_vazio(hom):
    return ids(hom) if _ler(hom) else set()


def arvore(dados):
    """Grupo "Fluxos" para a árvore do menu Dev/QA (versão nova), depois dos módulos."""
    if not dados:
        return ""
    h = [f'<details class="td-mod" id="mn-fluxos" data-modulo="fluxos"><summary><span class="td-ico td-i-mod" aria-hidden="true"></span>'
         f'<span class="td-mod-nome">Fluxos</span><span class="td-mod-n">1 fluxo</span></summary>'
         f'<details class="td-menu"><summary><span class="td-ico td-i-pasta" aria-hidden="true"></span>{E(NOME)} <span class="td-mod-n">{len(dados["telas"])}</span></summary><ul class="td-lista">'
         f'<li class="td-item"><span class="td-ico td-i-tela" aria-hidden="true"></span><a href="{PAGINA}">Abrir o fluxo completo (manual e passo a passo)</a></li>']
    for t in dados["telas"]:
        h.append(f'<li class="td-tela" data-nome="{E(t["nome"].lower())}" data-tem="1" data-sit="Validada nesta versão"><span class="td-ico td-i-tela" aria-hidden="true"></span>'
                 f'<a href="{PAGINA}#tela-{t["n"]}">{t["n"]}. {E(t["nome"])}</a> <small>({E(t["modulo"])})</small></li>')
    h.append("</ul></details></details>")
    return "".join(h)


def gerar(hom, destino, cabecalho, rodape, fichas):
    """Cria a página e copia as imagens. fichas: {id: {titulo, grav}}. Devolve os dados lidos (ou None se o fluxo não existe na origem)."""
    d = _ler(hom)
    if not d:
        return None
    destino = Path(destino)
    pasta = destino / IMG_DIR
    pasta.mkdir(parents=True, exist_ok=True)
    fluxo = Path(hom) / FLUXOGRAMA
    if fluxo.exists():
        shutil.copy2(fluxo, pasta / "fluxograma.png")
    for t in d["telas"]:
        for i in t["imgs"]:
            src = _origem_img(hom, i)
            if src.exists():
                shutil.copy2(src, pasta / _nome_img(i))
    word = ""
    w = Path(hom) / WORD
    if w.exists():
        dw = destino / "documentacao/arquivos/fluxos"
        dw.mkdir(parents=True, exist_ok=True)
        shutil.copy2(w, dw / w.name)
        word = f'<a class="botao" href="documentacao/arquivos/fluxos/{E(w.name.replace(" ", "%20"))}" download>⤓ Baixar em Word</a> '
    cont = {"trava": 0, "falha": 0, "passa": 0, "bloq": 0, "nt": 0}
    corpo = []
    fase = None
    for t in d["telas"]:
        cl, rot = _classe(t["res"], t["c"]["O que acontece hoje"])
        cont[cl] += 1
        if t["fase"] != fase:
            fase = t["fase"]
            corpo.append(f'<h2 class="fx-fase">{E(fase)}</h2>')
        lig = ", ".join(f'<a href="erros-novo/{i.lower()}.html">{i}</a>' + (f' ({E(fichas[i]["grav"])})' if i in fichas else "") for i in dict.fromkeys(ID.findall(t["c"]["Ficha"])))
        outras = re.sub(r"DV-[A-Z]+-N-\d+(?: \([^)]*\))?(?:, )?", "", t["c"]["Ficha"]).strip(" ,") 
        imgs = "".join(f'<p><img loading="lazy" src="{IMG_DIR}/{E(_nome_img(i))}" alt="Captura: {E(Path(i).stem)}"></p>' for i in t["imgs"] if (pasta / _nome_img(i)).exists())
        corpo.append(
            f'<details class="fx-tela fx-{cl}" id="tela-{t["n"]}"><summary><span class="fx-sel {cl}">{rot}</span>Tela {t["n"]} · {E(t["nome"])}'
            f'<small>{E(t["modulo"])} · {E(t["quem"])}</small></summary><div class="fx-in">'
            f'<p><b>Casos de teste:</b> {E(t["casos"])}</p>'
            f'<p><b>O que fazer:</b> {E(t["c"]["O que fazer"])}</p><p><b>O que deve acontecer:</b> {E(t["c"]["O que deve acontecer"])}</p>'
            f'<p><b>O que acontece hoje:</b> {E(t["c"]["O que acontece hoje"]).replace("**", "")}</p>'
            f'<p><b>Erros desta tela:</b> {lig or "nenhum registrado"}{(" · " + E(outras)) if outras and not lig else ""}</p>'
            f'<p><b>O que registrar no teste:</b> {E(t["c"]["O que registrar no teste"])}</p>{imgs}</div></details>')
    # regras e travas (texto do manual, antes da primeira fase)
    pre = d["pre"]
    regras = re.search(r"## Regras que valem em todas as telas\n\n(\|.*?)\n\n", pre, re.S)
    travas = re.search(r"## Onde o fluxo trava hoje\n\n(\|.*?)\n\n", pre, re.S)

    def tabela(m):
        if not m:
            return ""
        linhas = [l for l in m.group(1).splitlines() if not re.match(r"\|[-| ]+\|$", l)]
        out = ['<table class="fx-tab">']
        for k, l in enumerate(linhas):
            cel = [c.strip() for c in l.strip("|").split("|")]
            tag = "th" if k == 0 else "td"
            out.append("<tr>" + "".join(f"<{tag}>{E(c)}</{tag}>" for c in cel) + "</tr>")
        return "".join(out) + "</table>"
    resumo = (f'<p><b>{len(d["telas"])} telas:</b> {cont["trava"]} travam o fluxo, {cont["falha"]} com falhas, {cont["bloq"]} bloqueada no teste, {cont["nt"]} ainda não testadas e {cont["passa"]} funcionam '
              f'(situação na rodada 2, de 10/12/2026: 44 casos, 15 passaram, 24 falharam e 5 ficaram bloqueados; na rodada 1 foram 39 casos, 12 passaram, 22 falharam e 5 bloqueados). A corrente ainda não fecha: nenhum lote chega a ficar disponível.</p>')
    img_fluxo = f'<p><img src="{IMG_DIR}/fluxograma.png" alt="Fluxograma do recebimento de material em quarentena" style="max-width:100%"></p>' if fluxo.exists() else ""
    conteudo = (f'<main class="fx" id="conteudo"><nav class="trilha" aria-label="Você está em"><a href="index.html">Início</a> › <a href="telas.html">Dev/QA</a> › <span>Fluxos</span></nav>'
                f'<h1>Fluxo: {E(NOME)}</h1>'
                f'<p>Do cadastro dos usuários e da estrutura do estoque, passando pelo recebimento, pela quarentena e pela análise do Controle da Qualidade, até o lote aprovado disponível para uso (e, no desvio, o lote reprovado segregado). '
                f'Atravessa três módulos: Principal, Estoque e Controle da Qualidade. O ambiente de teste só tem informação fictícia.</p>'
                f'{resumo}<p>{word}<a class="botao" href="erros-novo.html#fluxo-recebimento-quarentena">Ver todos os erros deste fluxo</a></p>{img_fluxo}'
                f'<h2>Onde o fluxo trava hoje</h2>{tabela(travas)}<h2>Regras que valem em todas as telas</h2>{tabela(regras)}'
                f'<h2>Telas do fluxo, em ordem</h2><p>Para cada tela: o que fazer, o que deve acontecer, o que acontece hoje e os erros ligados a ela.</p>{"".join(corpo)}</main>')
    (destino / PAGINA).write_text(cabecalho(f"Fluxo: {NOME}", "").replace("</head>", f"<style>{CSS}</style></head>") + conteudo + rodape(""), encoding="utf-8")
    return d
