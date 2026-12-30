"""Páginas avulsas "Erros" e "Erros da versão nova".

  erros.html        página de entrada, com o botão "Erros"
  erros-novo.html   todos os erros encontrados na versão nova, módulo a módulo, numa página só (Abrir tudo / Fechar tudo, Word),
                    com o link de cada erro para a página "Erros desta tela" (passos e evidências)

Não altera nenhuma outra página nem o menu do alto. Fonte: homologacao/versao-nova/<módulo>/defeitos/DV-<sigla>-N-*.md.
Só entra o que é informação do erro: gravidade, tipo, tela, classe, passos, esperado, obtido, impacto. Defeito descartado não entra."""
import glob
import html
import re
import shutil
from pathlib import Path

import markdown

import fluxo_rq
import higiene

E = html.escape
MODS = [("principal", "Principal", "1.principal", "PRI"), ("estoque", "Estoque", "3.estoque", "EST"),
        ("controle-qualidade", "Controle da Qualidade", "4.controle_qualidade", "CQ"),
        ("garantia-qualidade", "Garantia da Qualidade", "5.garantia_qualidade", "GQ"), ("controle-documentos", "Controle de Documentos", "6.controle_documento", "DOC"),
        ("ope", "OPE (Gerador de OPE)", "9.ope", "OPE")]
ORDEM = {"Crítica": 0, "Alta": 1, "Média": 2, "Baixa": 3, "A confirmar": 4}
COR = {"Crítica": "#7a1020", "Alta": "#b3261e", "Média": "#b26a00", "Baixa": "#3f6aa0", "A confirmar": "#5b6472"}
CAMPOS = ["Situação", "Tipo", "Tela", "Classe na versão nova", "Rodada"]
SECOES = ("Passos para reproduzir", "Passos observados", "Esperado", "Obtido", "Impacto", "Onde ver o caso", "Cadeia de código")
WORD = "LabMedSys - Defeitos Encontrados na Versao Nova.docx"
CSS = """
main.conteudo{max-width:1100px;margin:0 auto;padding:1.5rem 1.25rem}
.en-card{color:inherit;text-decoration:none}
.en-card:hover{border-color:#f57c00}
.en-topo{display:flex;gap:.75rem;flex-wrap:wrap;align-items:center;margin:1rem 0}
.en-mod{margin:1.2rem 0;border:1px solid var(--borda,#d9dee6);border-radius:12px;background:var(--cartao,transparent)}
.en-mod>summary{cursor:pointer;padding:.9rem 1.1rem;font-weight:700;font-size:1.15rem;list-style:none}
.en-mod>summary small{font-weight:500;opacity:.75;margin-left:.5rem}
.en-corpo{padding:0 1.1rem 1rem}
.en-tab{width:100%;border-collapse:collapse;margin:.5rem 0 1rem;font-size:.92rem}
.en-tab th,.en-tab td{padding:.4rem .55rem;border-bottom:1px solid var(--borda,#d9dee6);text-align:left;vertical-align:top}
.en-ficha{border:1px solid var(--borda,#d9dee6);border-radius:10px;margin:.5rem 0}
.en-ficha>summary{cursor:pointer;padding:.65rem .9rem;font-weight:600;list-style:none}
.en-ficha .en-in{padding:0 .9rem .9rem}
.en-grav{display:inline-block;padding:.05rem .5rem;border-radius:999px;color:#fff;font-size:.78rem;margin-right:.4rem;background:var(--cor)}
.en-meta{font-size:.88rem;opacity:.85;margin:.2rem 0 .6rem}
.en-rot{font-weight:700;margin:.8rem 0 .2rem}
.en-class{margin:.6rem 0;padding:.5rem .8rem;border-left:5px solid #7c3aed;background:color-mix(in srgb,#7c3aed 7%,transparent);border-radius:6px}
.en-lista{margin:.2rem 0;padding-left:1.1rem}
.en-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:.9rem;margin:1.2rem 0}
.en-card{border:1px solid var(--borda,#d9dee6);border-radius:12px;padding:1rem}
.en-card b{font-size:1.6rem;display:block}
.en-grande{font-size:1.15rem;padding:.9rem 2rem}
.en-rev{display:inline-block;padding:.05rem .5rem;border-radius:999px;font-size:.78rem;font-weight:600;color:#fff;white-space:nowrap}
.rv-corrigido{background:#1b7f3b}.rv-repete{background:#b3261e}.rv-parte{background:#b26a00}.rv-piorou{background:#7a1020}.rv-nao{background:#5b6472}.rv-pendente{background:#8a93a2}
.en-tab tr.nv-novo td{background:color-mix(in srgb,#7c3aed 9%,transparent)}
.en-tab tr.nv-reg td{background:color-mix(in srgb,#b3261e 11%,transparent)}
.en-tab tr.nv-novo td:first-child{border-left:6px solid #7c3aed}
.en-tab tr.nv-reg td:first-child{border-left:6px solid #b3261e}
.en-nv{display:inline-block;padding:.1rem .55rem;border-radius:6px;font-size:.8rem;font-weight:800;letter-spacing:.02em;color:#fff;margin-right:.4rem}
.en-nv.novo{background:#7c3aed}.en-nv.reg{background:#b3261e}
.en-alerta{margin:.8rem 0;padding:.8rem 1rem;border-left:8px solid var(--cor);background:color-mix(in srgb,var(--cor) 10%,transparent);border-radius:8px;font-size:1.05rem}
.en-alerta b{display:block;font-size:1.15rem;margin-bottom:.2rem}
.en-aviso-topo{margin:1rem 0;padding:.8rem 1rem;border:2px solid #7c3aed;border-radius:10px;background:color-mix(in srgb,#7c3aed 7%,transparent)}
.en-filtro{margin:.8rem 0;padding:.7rem 1rem;border:2px solid var(--cor);border-radius:10px;display:flex;flex-wrap:wrap;gap:.6rem;align-items:center}
.en-filtro select{font-size:1rem;padding:.3rem .5rem;border-radius:6px;border:1px solid currentColor;background:transparent;color:inherit}
main[data-ver="erro"] .en-tab tbody tr[data-rev="corrigido"]{display:none}
main[data-so="1"] .en-tab tbody tr[data-nv=""]{display:none}
.en-rev-bloco{margin:.6rem 0;padding:.5rem .8rem;border-left:5px solid var(--cor);border-radius:6px;background:color-mix(in srgb,var(--cor) 8%,transparent)}
"""
JS = """
var enMain=document.getElementById('conteudo');
function enContar(){
 var n=0;document.querySelectorAll('details.en-mod').forEach(function(d){
  var v=0;d.querySelectorAll('tbody tr').forEach(function(r){if(r.offsetParent!==null)v++;});
  var s=d.querySelector('summary small');var a=s.getAttribute('data-orig');if(a===null){a=s.textContent;s.setAttribute('data-orig',a);}
  s.textContent=a+' · mostrando '+v;n+=v;});
 var o=document.getElementById('en-ver-n');if(o)o.textContent='Linhas na tela: '+n+' (um erro do fluxo aparece também no seu módulo).';}
document.querySelectorAll('[data-filtro]').forEach(function(b){b.addEventListener('click',function(){
 enMain.setAttribute('data-so',b.getAttribute('data-filtro'));enContar();});});
var enSel=document.getElementById('en-ver');
if(enSel){enSel.addEventListener('change',function(){enMain.setAttribute('data-ver',enSel.value);enContar();});}
enContar();
document.querySelectorAll('[data-abrir]').forEach(function(b){b.addEventListener('click',function(){
 var v=b.getAttribute('data-abrir')==='1';document.querySelectorAll('details.en-mod').forEach(function(d){d.open=v;});});});
"""


def grav(txt):
    t = (txt or "").strip().strip("*").strip().lower()
    for k in ("Crítica", "Alta", "Média", "Baixa", "Descartada"):
        if t.startswith(k.lower()):
            return k
    return "A confirmar"


def md(txt):
    return markdown.markdown(higiene.redigir(txt), extensions=["tables", "sane_lists"]).replace("<table>", '<div class="tabela"><table>').replace("</table>", "</table></div>")


def ler(f):
    t = Path(f).read_text(encoding="utf-8")
    m = re.match(r"#\s*(DV-[A-Z]+-N-\d+)\s*[:—-]?\s*(.*)", t)
    if not m:
        return None
    cab = {}
    for k in ["Gravidade"] + CAMPOS:
        x = re.search(r"\*\*%s\*\*\s*\|\s*(.*?)\s*\|\s*$" % re.escape(k), t, re.M)
        cab[k] = x.group(1).strip() if x else ""
    sec = []
    for p in re.split(r"^## ", t, flags=re.M)[1:]:
        tit, _, corpo = p.partition("\n")
        if tit.strip().startswith(SECOES) and corpo.strip():
            sec.append((tit.strip(), corpo.strip()))
    rets = [p for p in re.split(r"^## ", t, flags=re.M)[1:] if p.strip().lower().startswith("reteste")]
    return dict(id=m.group(1), titulo=m.group(2).strip(), grav=grav(cab["Gravidade"]), cab=cab, sec=sec, rets=rets)


def classificacao(hom):
    import csv
    arq = Path(hom) / "versao-nova/classificacao-erros.csv"
    if not arq.exists():
        return {}
    with open(arq, encoding="utf-8-sig") as f:
        return {r["id"]: r for r in csv.DictReader(f, delimiter=";")}


def carregar(hom):
    out = []
    for mid, nome, pasta, sigla in MODS:
        itens = [x for x in (ler(f) for f in sorted(glob.glob(str(Path(hom) / "versao-nova" / pasta / "defeitos" / f"DV-{sigla}-N-*.md")))) if x and x["grav"] != "Descartada"]
        itens.sort(key=lambda r: (ORDEM[r["grav"]], r["id"]))
        out.append((mid, nome, itens))
    return out


REV = [("corrigido", "Corrigido", "rv-corrigido"), ("repete", "Repete", "rv-repete"), ("parte", "Em partes", "rv-parte"),
       ("piorou", "Piorou", "rv-piorou"), ("nao", "Não foi possível", "rv-nao"), ("pendente", "Não revalidado", "rv-pendente"), ("novo", "Defeito novo", "rv-nao")]
REVCOR = {"corrigido": "#1b7f3b", "repete": "#b3261e", "parte": "#b26a00", "piorou": "#7a1020", "nao": "#5b6472", "pendente": "#8a93a2", "novo": "#5b6472"}


def revalidacao(x):
    """Situação do erro na revalidação, lida da própria ficha: a situação 'Corrigida' ou o resultado do último reteste.
    Devolve (chave, rótulo, classe CSS, data do reteste ou ''). O erro corrigido continua na lista; só ganha esta marca."""
    sit = (x["cab"].get("Situação") or "").strip().lower()
    data = ""
    rets = x.get("rets") or []
    if rets:
        m = re.match(r"reteste(?: parcial)?(?: de)?\s*([0-9]{1,2}/[0-9]{1,2}(?:/[0-9]{2,4})?)", rets[-1].strip().lower())
        data = m.group(1) if m else ""
    # Situação padronizada (09/12/2026): "<Status> em dd/mm/aaaa"; a data da própria linha vale mais que a do reteste.
    mdat = re.search(r"(\d{2}/\d{2}/\d{4})", sit)
    if sit.startswith(("corrigido em", "repete em", "em partes em", "não revalidado", "aberto em")):
        if mdat:
            data = mdat.group(1)
        ch = ("corrigido" if sit.startswith("corrigido") else "repete" if sit.startswith("repete") else
              "parte" if sit.startswith("em partes") else "novo" if sit.startswith("aberto") else "pendente")
    elif sit.startswith("corrigid"):
        ch = "parte" if "em parte" in sit else "corrigido"
    elif rets:
        corpo = re.sub(r"\s+", " ", rets[-1][:900]).lower()
        if "piorou" in corpo:
            ch = "piorou"
        elif re.search(r"corrigid[oa]\s+em\s+parte|em parte", corpo[:400]):
            ch = "parte"
        elif re.search(r"n[ãa]o se repete|corrigid[oa]", corpo[:400]) and not re.search(r"\brepete\b(?!\w)", corpo[:120].replace("não se repete", "")):
            ch = "corrigido"
        elif re.search(r"\brepete\b|continua|persiste|mesmo erro", corpo[:400]):
            ch = "repete"
        elif re.search(r"n[ãa]o foi poss[ií]vel|n[ãa]o reteste|bloqueado", corpo[:400]):
            ch = "nao"
        else:
            ch = "pendente"
    else:
        ch = "pendente"
    rot, css = next((r, c) for k, r, c in REV if k == ch)
    if not data and mdat and ch != "pendente":
        data = mdat.group(1)
    return ch, rot, css, data


def selo_rev(x, rotulos=None):
    """rotulos: troca de nome só na exibição (no fluxo, "Repete" aparece como "Erro")."""
    ch, rot, css, data = revalidacao(x)
    rot = (rotulos or {}).get(rot, rot)
    return f'<span class="en-rev {css}">{E(rot)}</span>' + (f' <small>({E(data)})</small>' if data else "")


def destaque_novo(c):
    """Erro que a versão nova tem e o legado NÃO tinha: 'reg' (o legado funcionava) ou 'novo' (não existia no legado). Senão ''."""
    if not c:
        return ""
    novo = (c.get("erro_novo") or "").strip().lower().startswith("sim")
    leg = (c.get("tambem_no_legado") or "").strip().lower()
    if not novo or not leg.startswith("não") or leg.startswith("não se sabe"):
        return ""
    return "reg" if "funcionava" in leg else "novo"


def selo_novo(d):
    return {"reg": '<span class="en-nv reg">REGRESSÃO</span>', "novo": '<span class="en-nv novo">NOVO NA VERSÃO NOVA</span>'}.get(d, "")


def links(erros, novo):
    """id do defeito -> endereço da página "Erros desta tela" (a partir da raiz do portal)."""
    out = {}
    for (v, mid), d in erros.items():
        if v != "novo" or mid not in novo:
            continue
        for t in novo[mid]["telas"]:
            for x in d["por_tela"].get(t["chave"], []):
                out.setdefault(x["id"], f"documentacao/novo/{mid}/{t['slug']}-erros.html")
        for x in d["sem"]:
            out.setdefault(x["id"], f"documentacao/novo/{mid}/sem-tela-erros.html")
    return out


def _fechado(x):
    sit = (x["cab"].get("Situação") or "")
    return f' <i>({E(sit.split("(")[0].strip().lower())})</i>' if re.match(r"(Corrigid|Fechad)", sit) else ""


def _curto(txt):
    return txt.split(":")[0].split(" (")[0]


def _celulas(c):
    if not c:
        return "<td>—</td><td>—</td><td>—</td>"
    return f'<td>{E(_curto(c["erro_novo"]))}</td><td>{E(_curto(c["tambem_no_legado"]))}</td><td>{E(c["contraria_norma"])}</td>'


def bloco_classificacao(c):
    if not c:
        return ""
    art = f' <i>({E(c["artigo"])})</i>' if c["artigo"] else ""
    return (f'<div class="en-class"><p class="en-rot">Classificação do erro</p><ul class="en-lista">'
            f'<li><b>É um erro novo?</b> {E(c["erro_novo"])}</li><li><b>Também acontece no legado?</b> {E(c["tambem_no_legado"])}</li>'
            f'<li><b>Contraria a norma da ANVISA?</b> {E(c["contraria_norma"])}{art}</li></ul>'
            f'<p class="en-meta">Leitura da homologação, a confirmar com a Qualidade.</p></div>')


def evidencias_html(x, ev):
    """Capturas do erro dentro da própria página (sem botão extra). ev = {id: [(url a partir de erros-novo/, legenda)]}."""
    imgs = ev.get(x["id"]) or []
    if not imgs:
        return '<p class="en-rot">Evidências</p><p>Sem captura de tela registrada para este erro.</p>'
    return ('<p class="en-rot">Evidências (capturas da tela)</p><div class="er-evid">' + "".join(
        f'<figure><a href="{E(u)}" target="_blank" rel="noopener"><img src="{E(u)}" alt="{E(l or "Captura da tela do erro " + x["id"])}" loading="lazy"></a>'
        + (f"<figcaption>{E(l)}</figcaption>" if l else "") + "</figure>" for u, l in imgs) + "</div>")


def corpo_ficha(x, lig, ev=None):
    ver = ""
    meta = " · ".join(f"<b>{E(k)}:</b> {E(x['cab'][k])}" for k in CAMPOS if x["cab"].get(k))
    corpo = "".join(f'<p class="en-rot">{E(t)}</p>{md(c)}' for t, c in x["sec"])
    d = destaque_novo(CLASS.get(x["id"]))
    alerta = ""
    if d:
        txt = ("Este erro NÃO existia no legado: lá a função trabalhava, e na versão nova deixou de trabalhar (regressão)." if d == "reg"
               else "Este erro NÃO existia no legado: aparece só na versão nova.")
        alerta = f'<div class="en-alerta" style="--cor:{"#b3261e" if d == "reg" else "#7c3aed"}"><b>{selo_novo(d)}</b>{E(txt)}</div>'
    ch, rot, css, data = revalidacao(x)
    rev = (f'<div class="en-rev-bloco" style="--cor:{REVCOR[ch]}"><b>Revalidação:</b> <span class="en-rev {css}">{E(rot)}</span>'
           + (f' (reteste de {E(data)})' if data else "")
           + ("" if ch != "corrigido" else " O erro continua listado, como registro do que foi encontrado e corrigido.") + '</div>')
    return (f'{alerta}<p class="en-meta"><span class="en-grav" style="--cor:{COR[x["grav"]]}">{E(x["grav"])}</span> {meta}</p>{rev}{bloco_classificacao(CLASS.get(x["id"]))}{ver}{corpo}{evidencias_html(x, ev or {})}')


CLASS = {}


def pagina(hom, destino, erros, novo, cabecalho, rodape):
    """Uma lista só (erros-novo.html, por módulo, com tabela) e uma página por erro (erros-novo/<id>.html) com a ficha e o botão das evidências."""
    CLASS.clear()
    CLASS.update(classificacao(hom))
    dados = carregar(hom)
    lig = links(erros, novo)
    total = sum(len(i) for _, _, i in dados)
    tg = {k: sum(1 for _, _, i in dados for x in i if x["grav"] == k) for k in ORDEM}
    n_reg = sum(1 for _, _, i in dados for x in i if destaque_novo(CLASS.get(x["id"])) == "reg")
    n_novo = sum(1 for _, _, i in dados for x in i if destaque_novo(CLASS.get(x["id"])) == "novo")
    rv = {k: sum(1 for _, _, i in dados for x in i if revalidacao(x)[0] == k) for k, _r, _c in REV}
    word_src = Path(hom) / "versao-nova/defeitos-encontrados" / WORD
    word = ""
    if word_src.exists():
        d = Path(destino) / "documentacao/arquivos/erros-novo"
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy2(word_src, d / WORD)
        word = f'<a class="botao" href="documentacao/arquivos/erros-novo/{WORD.replace(" ", "%20")}" download>⤓ Baixar em Word</a>'
    pasta = Path(destino) / "erros-novo"
    pasta.mkdir(exist_ok=True)
    ev = {}
    for (v, mid_), d_ in erros.items():
        if v != "novo":
            continue
        for lista in list(d_["por_tela"].values()) + [d_["sem"]]:
            for dd in lista:
                if dd["id"] in ev:
                    continue
                itens = []
                for i, (_a, leg) in enumerate(dd["evid"]):
                    n = f'{dd["id"].lower()}-{i + 1}.png'
                    if (Path(destino) / "documentacao/img" / mid_ / "erros" / n).exists():
                        itens.append((f"../documentacao/img/{mid_}/erros/{n}", higiene.redigir(leg or "")))
                ev[dd["id"]] = itens
    secs = []
    _ids_fluxo = fluxo_rq.ids_ou_vazio(hom)
    if _ids_fluxo:
        _it = sorted((x for _m, _n, _i in dados for x in _i if x["id"] in _ids_fluxo), key=lambda r: (ORDEM[r["grav"]], r["id"]))
        _c = {k: sum(1 for x in _it if x["grav"] == k) for k in ORDEM}
        _linhas = "".join(
            f'<tr data-rev="{revalidacao(x)[0]}"><td><a href="erros-novo/{x["id"].lower()}.html">{E(x["id"])}</a></td><td>{E(x["grav"])}</td><td>{E(x["cab"].get("Tela") or "—")}</td><td>{E(x["titulo"])}{_fechado(x)}</td><td>{selo_rev(x, {"Repete": "Erro"})}</td></tr>' for x in _it)
        secs.append(f'<details class="en-mod" id="fluxo-recebimento-quarentena" open><summary>Fluxo: {E(fluxo_rq.NOME)}<small>{len(_it)} erros · '
                    + ", ".join(f"{n} {k}" for k, n in _c.items() if n)
                    + f'</small></summary><div class="en-corpo"><p>Todos os erros que aparecem ao percorrer o fluxo do início ao fim, nos três módulos (Principal, Estoque e Controle da Qualidade). '
                      f'<a href="{fluxo_rq.PAGINA}">Abrir o fluxo, tela por tela</a>.</p><table class="en-tab"><thead><tr><th>Defeito</th><th>Gravidade</th><th>Tela</th><th>Título</th><th>Revalidação</th></tr></thead><tbody>{_linhas}</tbody></table></div></details>')
    for mid, nome, itens in dados:
        c = {k: sum(1 for x in itens if x["grav"] == k) for k in ORDEM}
        resumo = ", ".join(f"{n} {k}" for k, n in c.items() if n)
        def _linha(x):
            d = destaque_novo(CLASS.get(x["id"]))
            cls = f' class="nv-{d}"' if d else ""
            return (f'<tr{cls} data-nv="{d}" data-rev="{revalidacao(x)[0]}"><td><a href="erros-novo/{x["id"].lower()}.html">{E(x["id"])}</a></td><td>{E(x["grav"])}</td><td>{E(x["cab"].get("Tela") or "—")}</td>'
                    f'<td>{selo_novo(d)}{E(x["titulo"])}{_fechado(x)}</td><td>{selo_rev(x)}</td>{_celulas(CLASS.get(x["id"]))}</tr>')
        tab = ('<table class="en-tab"><thead><tr><th>Defeito</th><th>Gravidade</th><th>Tela</th><th>Título</th><th>Revalidação</th><th>Erro novo?</th><th>No legado?</th><th>Contraria a norma?</th></tr></thead><tbody>'
               + "".join(_linha(x) for x in itens) + "</tbody></table>")
        secs.append(f'<details class="en-mod" id="{mid}" open><summary>{E(nome)}<small>{len(itens)} erros · {E(resumo)}</small></summary><div class="en-corpo">{tab}</div></details>')
        for x in itens:
            c2 = (f'<main class="conteudo" id="conteudo"><p><a href="../erros-novo.html#{mid}">← Erros: {E(nome)}</a></p><h1>{E(x["id"])}: {E(x["titulo"])}</h1>'
                  f'<p class="en-meta">Versão nova · {E(nome)}</p>{corpo_ficha(x, lig, ev)}</main>')
            (pasta / f'{x["id"].lower()}.html').write_text(
                cabecalho(f'{x["id"]}: {x["titulo"]}', "../").replace("</head>", f"<style>{CSS}</style></head>") + c2 + rodape("../"), encoding="utf-8")
    corpo = (f'<main class="conteudo" id="conteudo" data-ver="erro" data-so="0">{TRILHA_N}<p><a href="erros-legado.html">Ver os erros do legado</a></p><h1>Erros encontrados na versão nova</h1>'
             f'<p>Todos os erros encontrados nos testes de tela da versão nova (de 17/10 a 20/11/2026), módulo a módulo. O ambiente de teste só tem informação fictícia. Clique no defeito para ver o que fazer para reproduzir, o que era esperado, o que aconteceu e o impacto, e o botão para a tela do erro, com as evidências. Tela provisória (ainda por construir) não é erro.</p>'
             f'<p><b>{total} erros:</b> ' + ", ".join(f"{n} {k}" for k, n in tg.items() if n) + '.</p>'
             f'<div class="en-aviso-topo"><p><b>{n_reg + n_novo} erros que o legado não tinha</b> (destacados em cor nas listas): '
             f'<span class="en-nv reg">REGRESSÃO</span> {n_reg} (o legado funcionava) e <span class="en-nv novo">NOVO NA VERSÃO NOVA</span> {n_novo} (não existia no legado). '
             '<button class="botao" type="button" data-filtro="1">Mostrar só esses</button> <button class="botao" type="button" data-filtro="0">Mostrar todos</button></p>'
             '<p><b>Revalidação</b> (os erros corrigidos <u>não saem da lista</u>: ficam com a marca "Corrigido"): ' + ", ".join(f"{n} {r.lower()}" for k, r, _c in REV for n in [rv[k]] if n) + '.</p></div>'
             f'<div class="en-filtro"><label for="en-ver"><b>Mostrar:</b></label> <select id="en-ver"><option value="erro" selected>Só os que ainda têm erro (padrão)</option><option value="todos">Todos, inclusive os corrigidos</option></select> <small>"Ainda têm erro" = repete, corrigido em partes, ainda não retestado ou não revalidado. {rv.get("corrigido", 0)} erros corrigidos ficam escondidos até você escolher "Todos".</small> <small id="en-ver-n"></small></div>'
             f'<div class="en-topo"><button class="botao" type="button" data-abrir="1">Abrir tudo</button><button class="botao" type="button" data-abrir="0">Fechar tudo</button>{word}</div>{"".join(secs)}</main>')
    (Path(destino) / "erros-novo.html").write_text(
        cabecalho("Erros encontrados na versão nova", "").replace("</head>", f"<style>{CSS}</style></head>") + corpo + rodape("").replace("</body>", f"<script>{JS}</script></body>"), encoding="utf-8")
    _paginas_legado_e_entrada(hom, destino, cabecalho, rodape, dados)
    return total


TRILHA_L = '<nav class="trilha" aria-label="Você está em"><a href="index.html">Início</a> › <a href="erros.html">Erros</a> › <span>Legado</span></nav>'
TRILHA_E = '<nav class="trilha" aria-label="Você está em"><a href="index.html">Início</a> › <span>Erros</span></nav>'
TRILHA_N = '<nav class="trilha" aria-label="Você está em"><a href="index.html">Início</a> › <a href="erros.html">Erros</a> › <span>Versão nova</span></nav>'


def _paginas_legado_e_entrada(hom, destino, cabecalho, rodape, dados_novo):
    """erros-legado.html: os erros do sistema entregue pelo fornecedor, por módulo, com os números DO LEGADO.
    erros.html: a entrada, que mostra Legado e Novo lado a lado (cada um com os seus números) e leva a cada lista.
    Antes, erros.html levava só à lista da versão nova e quem entrava pelo lado Legado via os números do Novo."""
    import erros_tela
    leg = []
    for mid, nome, pasta, sig in MODS:
        itens = [d for d in erros_tela.carregar_legado(hom, mid) if (d.get("situacao") or "Aberto") != "Descartado"]
        leg.append((mid, nome, itens))
    novo = {mid: itens for mid, _n, itens in dados_novo}
    tl = {k: sum(1 for _m, _n, i in leg for x in i if x["gravidade"] == k) for k in ORDEM}
    total_l = sum(len(i) for _m, _n, i in leg)
    total_n = sum(len(i) for i in novo.values())
    linhas = []
    for mid, nome, itens in leg:
        c = {k: sum(1 for x in itens if x["gravidade"] == k) for k in ORDEM}
        resumo = ", ".join(f"{n} {k}" for k, n in c.items() if n)
        pagina_mod = f"documentacao/{mid}/defeitos-para-correcao.html"
        existe = (Path(destino) / pagina_mod).exists()
        link = f'<a href="{pagina_mod}">Ver os defeitos do módulo</a>' if existe else "—"
        linhas.append(f"<tr><td>{E(nome)}</td><td>{len(itens)}</td><td>{E(resumo)}</td><td>{link}</td></tr>")
    css = f"<style>{CSS}</style>"
    secs_l = []
    for mid, nome, itens in leg:
        c = {k: sum(1 for x in itens if x["gravidade"] == k) for k in ORDEM}
        resumo = ", ".join(f"{n} {k}" for k, n in c.items() if n)
        pagina_mod = f"documentacao/{mid}/defeitos-para-correcao.html"
        existe = (Path(destino) / pagina_mod).exists()
        ordenados = sorted(itens, key=lambda x: (ORDEM.get(x["gravidade"], 9), x["id"]))
        linhas_m = "".join(
            f'<tr><td>' + (f'<a href="{pagina_mod}#{x["id"].lower()}">{E(x["id"])}</a>' if existe else E(x["id"])) +
            f'</td><td>{E(x["gravidade"])}</td><td>{E(x.get("tela_txt") or "—")}</td><td>{E(x["titulo"])}</td><td>{E(x.get("tipo") or "—")}</td></tr>' for x in ordenados)
        if not itens:
            continue
        secs_l.append(f'<details class="en-mod" id="{mid}" open><summary>{E(nome)}<small>{len(itens)} erros · {E(resumo)}</small></summary><div class="en-corpo">'
                      '<table class="en-tab"><thead><tr><th>Defeito</th><th>Gravidade</th><th>Tela</th><th>Título</th><th>Tipo</th></tr></thead><tbody>' + linhas_m + '</tbody></table></div></details>')
    corpo_l = ('<main class="conteudo" id="conteudo">' + TRILHA_L + '<h1>Erros encontrados no legado</h1>'
               '<p>O legado é o sistema entregue pelo fornecedor. Estes são os erros encontrados nos testes de tela e na leitura do código dele, módulo a módulo, '
               'inclusive os de acesso e segurança. O ambiente de teste só tem informação fictícia. Cada módulo tem a sua página de defeitos, com o passo a passo e as evidências. '
               '<b>Os números da versão nova são outros</b>: ela é testada à parte e muitas telas dela ainda não foram testadas ou ainda não existem.</p>'
               f'<p><b>{total_l} erros no legado:</b> ' + ", ".join(f"{n} {k}" for k, n in tl.items() if n) + '.</p>'
               '<div class="en-topo"><button class="botao" type="button" data-abrir="1">Abrir tudo</button><button class="botao" type="button" data-abrir="0">Fechar tudo</button>'
               '<a class="botao" href="erros-novo.html">Ver os erros da versão nova →</a></div>' + "".join(secs_l) + '</main>')
    (Path(destino) / "erros-legado.html").write_text(
        cabecalho("Erros encontrados no legado", "").replace("</head>", css + "</head>") + corpo_l + rodape("").replace("</body>", f"<script>{JS}</script></body>"), encoding="utf-8")
    comp = []
    for mid, nome, itens in leg:
        n_novo = len(novo.get(mid, []))
        comp.append(f"<tr><td>{E(nome)}</td><td>{len(itens)}</td><td>{n_novo}</td></tr>")
    corpo_e = ('<main class="conteudo" id="conteudo">' + TRILHA_E + '<h1>Erros</h1>'
               '<p>Os erros estão em duas listas separadas, porque são dois sistemas: o <b>legado</b> (entregue pelo fornecedor) e a <b>versão nova</b> (a que o desenvolvimento está fazendo). '
               'Os números não são comparáveis um a um: a versão nova tem telas ainda não testadas e telas ainda provisórias.</p>'
               '<div class="en-topo"><a class="botao" href="erros-legado.html">Erros do legado (' + str(total_l) + ')</a> <a class="botao" href="erros-novo.html">Erros da versão nova (' + str(total_n) + ')</a></div>'
               '<table class="en-tab"><thead><tr><th>Módulo</th><th>Legado</th><th>Versão nova</th></tr></thead><tbody>' + "".join(comp) + f'<tr><td><b>Total</b></td><td><b>{total_l}</b></td><td><b>{total_n}</b></td></tr></tbody></table></main>')
    (Path(destino) / "erros.html").write_text(
        cabecalho("Erros", "").replace("</head>", css + "</head>") + corpo_e + rodape(""), encoding="utf-8")
    return total_l
