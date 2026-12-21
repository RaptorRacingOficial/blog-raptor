#!/usr/bin/env python3
"""Gera o Blog Raptor Racing (site estático).

Posts: src/posts/AAAA-MM-DD-slug.md, cabeçalho entre linhas '---' (status: rascunho esconde o post).
Produto no texto: [[produto:chave|nota]] vira cartão; [texto](produto:chave) vira link. Chaves em src/products.json.
Agenda: src/eventos.json. Configuração: src/site.json.
Uso: python3 build.py [--drafts]
"""
import json, re, shutil, sys, html, datetime as dt
from pathlib import Path
from urllib.parse import quote
import markdown

ROOT = Path(__file__).parent
SRC, OUT = ROOT / "src", ROOT / "dist"
CFG = json.loads((SRC / "site.json").read_text())
BASE, STORE = CFG["base"].rstrip("/"), CFG["loja"]
CDN = "https://images.tcdn.com.br/img/img_prod/1361472/"
DRAFTS = "--drafts" in sys.argv
PRODS = json.loads((SRC / "products.json").read_text())
EVENTS = json.loads((SRC / "eventos.json").read_text())
TODAY = dt.date.today()
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
CATS = {"competicoes": "Competições", "trilha": "Trilha e enduro", "equipamento": "Equipamento", "manutencao": "Manutenção"}
UFS = {"AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia", "CE": "Ceará", "DF": "Distrito Federal",
       "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso", "MS": "Mato Grosso do Sul", "MG": "Minas Gerais",
       "PA": "Pará", "PB": "Paraíba", "PR": "Paraná", "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
       "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina", "SP": "São Paulo", "SE": "Sergipe", "TO": "Tocantins"}
TIPOS = ["Trilha", "Enduro", "Motocross", "Velocross", "Rally", "Encontro"]
WA = f"https://wa.me/{CFG['whatsapp']}"

def esc(s): return html.escape(str(s), quote=True)
def ld_json(x):
    # JSON dentro de <script>: escapa < > & para nenhum texto fechar o bloco
    return json.dumps(x, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
SAFE_URL = re.compile(r"^https?://[^\s\"'<>]+$", re.I)
def data_br(d): return f"{d.day} de {MESES[d.month-1]} de {d.year}"
def plink(key, camp): return f"{STORE}{PRODS[key]['url']}?utm_source=blog&utm_medium=artigo&utm_campaign={camp}"
def pimg(key): return CDN + PRODS[key]["img"]
def img_url(src, w):
    return f"{src}?w={w}&q=75&auto=format&fit=crop" if src.startswith("http") else f"/img/{src}"

# ---------- posts ----------
def parse(path):
    _, head, body = path.read_text().split("---", 2)
    meta = {}
    for line in head.strip().splitlines():
        k, v = line.split(":", 1); meta[k.strip()] = v.strip()
    m = re.match(r"(\d{4}-\d{2}-\d{2})-(.+)\.md", path.name)
    meta.update(date=dt.date.fromisoformat(m.group(1)), slug=m.group(2), body=body.strip(),
                draft=meta.get("status", "publicado") == "rascunho",
                produtos=[p.strip() for p in meta.get("produtos", "").split(",") if p.strip()])
    return meta

def render_body(p):
    camp, cards = p["slug"], []
    def hold(m):
        k, nota = m.group(1), (m.group(2) or "").strip(); pr = PRODS[k]
        cards.append(f'<a class="prod" href="{plink(k, camp)}"><div class="pi"><img src="{pimg(k)}" alt="{esc(pr["nome"])}" width="300" height="300" loading="lazy"></div>'
                     f'<div><small>Na Raptor</small><b>{esc(pr["nome"])}</b><span>{esc(nota)}</span><em>Ver na loja</em></div></a>')
        return f"\n\nRTPRODCARD{len(cards)-1}\n\n"
    txt = re.sub(r"\[\[produto:([\w-]+)(?:\|([^\]]*))?\]\]", hold, p["body"])
    txt = re.sub(r"\]\(produto:([\w-]+)\)", lambda m: f"]({plink(m.group(1), camp)})", txt)
    out = markdown.markdown(txt, extensions=["tables", "smarty"])
    return re.sub(r"<p>RTPRODCARD(\d+)</p>", lambda m: cards[int(m.group(1))], out)

def watch_box(p):
    if not p.get("acompanhar"): return ""
    items = [x.split("|") for x in p["acompanhar"].split("; ") if "|" in x and SAFE_URL.match(x.split("|")[1].strip())]
    lis = "".join(f'<li><a href="{esc(u.strip())}" rel="noopener" target="_blank">{esc(n.strip())}</a></li>' for n, u in items)
    return f'<aside class="watch" aria-label="Onde acompanhar"><b>Onde acompanhar</b><ul>{lis}</ul></aside>'

def minutos(p): return max(2, round(len(p["body"].split()) / 200))

# ---------- eventos ----------
_ok = []
for e in EVENTS:
    # dados que vêm de organizadores: validar antes de publicar
    if e.get("uf") not in UFS or e.get("tipo") not in TIPOS or not SAFE_URL.match(e.get("link", "")):
        print(f'AVISO: evento ignorado por dado inválido (uf, tipo ou link): {e.get("id")}', file=sys.stderr); continue
    e["d0"], e["d1"] = dt.date.fromisoformat(e["inicio"]), dt.date.fromisoformat(e.get("fim") or e["inicio"])
    _ok.append(e)
EVENTS = _ok
UPCOMING = sorted([e for e in EVENTS if e["d1"] >= TODAY], key=lambda e: (not e.get("destaque"), e["d0"]))
UPCOMING.sort(key=lambda e: e["d0"])

def ev_date(e):
    a, b = e["d0"], e["d1"]
    if a == b: return f'<b>{a.day:02d}</b><span>{MESES[a.month-1][:3]}</span>'
    if a.month == b.month: return f'<b class="md">{a.day:02d}–{b.day:02d}</b><span>{MESES[a.month-1][:3]}</span>'
    return f'<b class="sm">{a.day:02d}/{a.month:02d}–{b.day:02d}/{b.month:02d}</b><span>{a.year}</span>'

def ev_card(e, compact=False, h='h3'):
    badge = '<span class="vip">Organizador parceiro</span>' if e.get("destaque") else ""
    extra = "" if compact else (f'<p class="ev-note">{esc(e["nota"])}</p>' if e.get("nota") else "") + \
        f'<p class="ev-src">Fonte: {esc(e.get("fonte", "organizador"))}. Confirme data e inscrições com o organizador.</p>'
    return (f'<article class="ev{" is-vip" if e.get("destaque") else ""}" data-uf="{esc(e["uf"])}" data-tipo="{esc(e["tipo"])}" '
            f'data-mes="{e["d0"]:%Y-%m}" data-fim="{e["d1"].isoformat()}">'
            f'<div class="ev-date">{ev_date(e)}</div><div class="ev-body"><div class="ev-tags"><span class="tag">{esc(e["tipo"])}</span>{badge}</div>'
            f'<{h}>{esc(e["nome"])}</{h}><p class="ev-where">{esc(e["cidade"])} · {esc(e["uf"])}</p>{extra}</div>'
            f'<a class="ev-cta" href="{esc(e["link"])}" rel="noopener" target="_blank">Ver evento</a></article>')

def ev_ld(e):
    return {"@context": "https://schema.org", "@type": "SportsEvent", "name": e["nome"], "startDate": e["d0"].isoformat(),
            "endDate": e["d1"].isoformat(), "eventStatus": "https://schema.org/EventScheduled",
            "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode", "sport": f'Motociclismo off-road ({e["tipo"]})',
            "url": e["link"], "location": {"@type": "Place", "name": f'{e["cidade"]} - {e["uf"]}',
            "address": {"@type": "PostalAddress", "addressLocality": e["cidade"], "addressRegion": e["uf"], "addressCountry": "BR"}},
            "organizer": {"@type": "Organization", "name": e.get("organizador", e["nome"])}}

# ---------- layout ----------
NAV = [("/", "Notícias", "home"), ("/calendario/", "Calendário Raptor", "agenda"), ("/anuncie/", "Anuncie seu evento", "anuncie")]

def page(title, desc, path, main, *, og=None, ld=None, kind="website", nav=None, noindex=False):
    url = f"{BASE}{path}"
    og = og if (og and og.startswith("http")) else f"{BASE}{og or '/img/capa.jpg'}"
    lds = "".join(f'<script type="application/ld+json">{ld_json(x)}</script>' for x in (ld or []))
    navh = "".join(f'<a href="{h}"{" aria-current=page" if k == nav else ""}>{t}</a>' for h, t, k in NAV)
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">{'<meta name="robots" content="noindex,follow">' if noindex else ''}
<link rel="canonical" href="{url}"><meta name="theme-color" content="#0b0b0b"><link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" type="image/png" sizes="32x32" href="/img/favicon-32.png"><link rel="apple-touch-icon" href="/img/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest">
<meta property="og:type" content="{kind}"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{og}"><meta property="og:locale" content="pt_BR"><meta property="og:site_name" content="Blog Raptor Racing">
<meta name="twitter:card" content="summary_large_image">
<link rel="alternate" type="application/rss+xml" title="Blog Raptor Racing" href="{BASE}/rss.xml">
<link rel="preload" href="/css/fonts/archivo-larga.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/css/blog.css">{lds}
</head><body><a class="skip" href="#conteudo">Pular para o conteúdo</a>
<header class="top"><div class="wrap"><a class="brand" href="/" aria-label="Blog Raptor Racing, início">
<img src="/img/logo-raptor.png" srcset="/img/logo-raptor@2x.png 2x" alt="Raptor Racing" width="120" height="56"><span>Blog</span></a>
<nav class="nav" aria-label="Principal">{navh}<a class="shop" href="{STORE}/?utm_source=blog&utm_medium=menu">Loja</a></nav></div></header>
<main id="conteudo">{main}</main>
<footer class="foot"><div class="wrap"><div class="row">
<div class="fb"><img src="/img/logo-raptor.png" srcset="/img/logo-raptor@2x.png 2x" alt="Raptor Racing" width="150" height="70" loading="lazy">
<p>Equipamento de motocross, trilha e enduro.<br>{esc(CFG["endereco"])}.</p></div>
<ul><li><b>Blog</b></li><li><a href="/">Notícias</a></li><li><a href="/calendario/">Calendário Raptor</a></li><li><a href="/anuncie/">Anuncie seu evento</a></li></ul>
<ul><li><b>Loja</b></li><li><a href="{STORE}/?utm_source=blog&utm_medium=rodape">Loja online</a></li>
<li><a href="{WA}">WhatsApp {esc(CFG["whatsapp_texto"])}</a></li><li><a href="{CFG["mapa"]}">Como chegar</a></li></ul>
</div><div class="legal">Raptor Racing Factory Parts - CNPJ 16.603.538/0001-20</div></div></footer>
</body></html>"""

def card_html(p, tag="h3", big=False):
    return (f'<a class="card{" feat" if big else ""}" href="/{p["slug"]}/"><div class="ph"><img src="{img_url(p["img"], 1200 if big else 700)}" '
            f'alt="{esc(p.get("alt", p["title"]))}" loading="{"eager" if big else "lazy"}"></div><div><div class="meta"><span class="tag">{CATS[p["cat"]]}</span>'
            f'<span>{data_br(p["date"])}</span></div><{tag}>{esc(p["title"])}</{tag}><p>{esc(p["desc"])}</p>'
            f'{"<span class=more>Ler artigo</span>" if big else ""}</div></a>')

def ev_strip(evs, title="Próximos eventos", link="/calendario/"):
    if not evs: return ""
    return (f'<section class="strip"><div class="wrap"><div class="strip-h"><h2>{title}</h2><a href="{link}">Ver calendário completo</a></div>'
            f'<div class="strip-grid">{"".join(ev_card(e, compact=True) for e in evs)}</div></div></section>')

CTA = (f'<section class="cta"><div class="wrap"><div><p class="kick">Para organizadores</p><h2>Seu evento no Calendário Raptor por R$ {CFG["plano_preco"]} por mês</h2>'
       f'<p>Trilhas, enduros, motocross e encontros. Quem procura evento no seu estado encontra o seu.</p></div>'
       f'<a class="btn" href="/anuncie/">Quero anunciar</a></div></section>')

def home(posts):
    hero = (f'<section class="hero"><video autoplay muted loop playsinline preload="metadata" poster="/img/capa.jpg" aria-hidden="true">'
            f'<source src="{CFG["video"]}" type="video/mp4"></video><div class="wrap hero-in"><p class="kick">Blog Raptor Racing</p>'
            f'<h1>Terra, pista<br>e trilha</h1><p class="lede">Notícias, guias de equipamento e o calendário de eventos off-road do Brasil, feitos por quem vive o esporte em Camboriú (SC).</p>'
            f'<div class="hero-btns"><a class="btn" href="/calendario/">Ver calendário de eventos</a><a class="btn ghost" href="{STORE}/?utm_source=blog&utm_medium=hero">Ir para a loja</a></div></div></section>')
    cats = "".join(f'<a href="/categoria/{k}/">{v}</a>' for k, v in CATS.items() if any(p["cat"] == k for p in posts))
    body = f'<div class="wrap"><div class="sec-h"><h2>Últimas do blog</h2><div class="cats">{cats}</div></div>'
    if posts:
        body += card_html(posts[0], "h2", big=True)
        if posts[1:]: body += '<div class="grid">' + "".join(card_html(p) for p in posts[1:]) + "</div>"
    body += "</div>"
    ld = [{"@context": "https://schema.org", "@type": "Blog", "name": "Blog Raptor Racing", "url": BASE + "/", "inLanguage": "pt-BR",
           "publisher": {"@type": "Organization", "name": "Raptor Racing", "url": STORE, "logo": BASE + "/img/logo-raptor@2x.png"}}]
    return page("Blog Raptor Racing | Motocross, trilha, enduro e calendário de eventos",
                "Notícias, guias de equipamento e calendário de eventos off-road por estado. Blog da Raptor Racing, de Camboriú (SC).",
                "/", hero + ev_strip(UPCOMING[:4]) + body + CTA, ld=ld, nav="home")

def listing(posts, k):
    v = CATS[k]
    main = (f'<section class="band"><div class="wrap"><p class="kick">Categoria</p><h1>{esc(v)}</h1></div></section><div class="wrap">'
            + card_html(posts[0], "h2", big=True) + ('<div class="grid">' + "".join(card_html(p) for p in posts[1:]) + "</div>" if posts[1:] else "") + "</div>")
    return page(f"{v} | Blog Raptor Racing", f"Artigos de {v.lower()} do Blog Raptor Racing.", f"/categoria/{k}/", main, nav="home")

def article(p, others):
    body = render_body(p)
    gear = "".join(f'<a class="gp" href="{plink(k, p["slug"])}"><div class="pi"><img src="{pimg(k)}" alt="{esc(PRODS[k]["nome"])}" loading="lazy" width="300" height="300"></div>'
                   f'<b>{esc(PRODS[k]["nome"])}</b><span>Ver na loja</span></a>' for k in p["produtos"][:4])
    url = f'{BASE}/{p["slug"]}/'
    credit = ""
    if p.get("credito"):
        who, link = p["credito"].split("|")
        credit = f'<p class="credit">Foto: <a href="{link}?utm_source=raptor_racing_blog&utm_medium=referral">{esc(who)}</a> / Unsplash</p>'
    ld = [{"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "description": p["desc"],
           "image": img_url(p["img"], 1600), "datePublished": p["date"].isoformat(), "dateModified": p["date"].isoformat(),
           "inLanguage": "pt-BR", "mainEntityOfPage": url, "articleSection": CATS[p["cat"]],
           "author": {"@type": "Organization", "name": "Equipe Raptor Racing", "url": STORE},
           "publisher": {"@type": "Organization", "name": "Raptor Racing", "url": STORE, "logo": {"@type": "ImageObject", "url": BASE + "/img/logo-raptor@2x.png"}}},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Blog", "item": BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": CATS[p["cat"]], "item": f'{BASE}/categoria/{p["cat"]}/'},
              {"@type": "ListItem", "position": 3, "name": p["title"], "item": url}]}]
    main = (f'<article><header class="art-top"><div class="wrap"><div class="crumbs"><a href="/">Blog</a> / <a href="/categoria/{p["cat"]}/">{CATS[p["cat"]]}</a></div>'
            f'<span class="tag">{CATS[p["cat"]]}</span><h1>{esc(p["title"])}</h1><p class="lede">{esc(p["desc"])}</p>'
            f'<div class="byline"><span>Equipe Raptor Racing</span><time datetime="{p["date"].isoformat()}">{data_br(p["date"])}</time><span>{minutos(p)} min de leitura</span></div></div></header>'
            f'<div class="wrap"><div class="hero-ph"><img src="{img_url(p["img"], 2000)}" alt="{esc(p.get("alt", p["title"]))}" fetchpriority="high"></div>{credit}'
            f'<div class="body">{watch_box(p)}{body}</div></div>'
            + (f'<section class="gear"><div class="wrap"><h2>Citados no artigo</h2><div class="gear-grid">{gear}</div></div></section>' if gear else "")
            + "</article>" + ev_strip(UPCOMING[:4])
            + (f'<section class="next"><div class="wrap"><h2>Leia também</h2><div class="grid">{"".join(card_html(o) for o in others[:3])}</div></div></section>' if others else ""))
    return page(f'{p["title"]} | Blog Raptor Racing', p["desc"], f'/{p["slug"]}/', main, og=img_url(p["img"], 1200), ld=ld, kind="article", nav="home")

# ---------- agenda ----------
def agenda(uf=None):
    evs = [e for e in UPCOMING if not uf or e["uf"] == uf]
    counts = {u: sum(1 for e in UPCOMING if e["uf"] == u) for u in UFS}
    opts = '<option value="">Todo o Brasil</option>' + "".join(
        f'<option value="{u}"{" selected" if u == uf else ""}>{n}{f" ({counts[u]})" if counts[u] else ""}</option>' for u, n in UFS.items())
    meses = sorted({e["d0"].strftime("%Y-%m") for e in UPCOMING})
    mopts = '<option value="">Qualquer mês</option>' + "".join(
        f'<option value="{m}">{MESES[int(m[5:])-1].capitalize()} de {m[:4]}</option>' for m in meses)
    chips = '<button type="button" class="chip" aria-pressed="true" data-tipo="">Todos</button>' + "".join(
        f'<button type="button" class="chip" aria-pressed="false" data-tipo="{t}">{t}</button>' for t in TIPOS if any(e["tipo"] == t for e in UPCOMING))
    nome = UFS.get(uf)
    h1 = f"Eventos off-road em {nome}" if uf else "Calendário Raptor"
    lede = (f"Trilhas, enduros, motocross e rallies em {nome}. Escolha outro estado para ver mais." if uf else
            "Trilhas, enduros, motocross e rallies pelo Brasil. Escolha o seu estado e veja o que tem perto de você.")
    empty_uf = f' em {nome}' if uf else ''
    main = (f'<section class="band img" style="--bg:url(/img/agenda.jpg)"><div class="wrap"><p class="kick">Calendário Raptor</p><h1>{esc(h1)}</h1>'
            f'<p class="lede">{lede}</p></div></section>'
            f'<div class="wrap"><form class="filters" id="filtros" aria-label="Filtrar eventos">'
            f'<label>Estado<select id="f-uf" name="uf" data-fixed="{uf or ""}">{opts}</select></label>'
            f'<label>Mês<select id="f-mes" name="mes">{mopts}</select></label>'
            f'<div class="chips" role="group" aria-label="Modalidade">{chips}</div></form>'
            f'<p class="count" id="count" aria-live="polite">{len(evs)} evento{"s" if len(evs) != 1 else ""}</p>'
            f'<div class="evs" id="evs">{"".join(ev_card(e, h='h2') for e in (evs if uf else UPCOMING))}</div>'
            f'<div class="empty" id="empty" hidden><h2>Nenhum evento{empty_uf} por enquanto</h2>'
            f'<p>Organiza trilha, enduro ou motocross na sua região? Coloque seu evento aqui por R$ {CFG["plano_preco"]} por mês.</p>'
            f'<a class="btn" href="/anuncie/">Anunciar meu evento</a></div>'
            f'<p class="disclaimer">As datas vêm dos organizadores e de fontes públicas e podem mudar. Sempre confirme no site ou nas redes do evento antes de viajar. '
            f'Viu um erro? <a href="{WA}?text={quote("Oi! Vi um erro no Calendário Raptor do blog:")}">Avise pelo WhatsApp</a>.</p>'
            f'<nav class="ufs" aria-label="Eventos por estado"><h2>Eventos por estado</h2>'
            + "".join(f'<a href="/calendario/{u.lower()}/"{" aria-current=page" if u == uf else ""}>{n}{f" <i>{counts[u]}</i>" if counts[u] else ""}</a>' for u, n in UFS.items())
            + f'</nav></div>{CTA}<script src="/js/agenda.js" defer></script>')
    ld = [ev_ld(e) for e in evs[:40]]
    title = f"Eventos off-road em {nome} 2027: trilhas, enduro e motocross | Raptor" if uf else "Calendário Raptor 2027: trilhas, enduro e motocross por estado"
    desc = (f"Calendário de trilhas de moto, enduros, motocross e rallies em {nome}. Filtre por mês e modalidade." if uf else
            "Calendário de trilhas de moto, enduros, motocross e rallies no Brasil. Filtre por estado, mês e modalidade.")
    path = f"/calendario/{uf.lower()}/" if uf else "/calendario/"
    return page(title, desc, path, main, og="/img/agenda.jpg", ld=ld, nav="agenda", noindex=bool(uf) and not evs)

def anuncie():
    p = CFG["plano_preco"]
    pay = (f'<a class="btn" href="{CFG["plano_link"]}" rel="noopener">Assinar por R$ {p}/mês no Mercado Pago</a>' if CFG.get("plano_link") else
           '<p class="note">Depois que você enviar, a gente responde no WhatsApp com o link de pagamento do Mercado Pago.</p>')
    tipos = "".join(f'<option>{t}</option>' for t in TIPOS)
    ufs = '<option value="">Escolha</option>' + "".join(f'<option value="{u}">{n}</option>' for u, n in UFS.items())
    faq = [("Quanto custa?", f"R$ {p} por mês, no cartão pelo Mercado Pago. Você cancela quando quiser e o anúncio sai no fim do mês já pago."),
           ("Quantos eventos posso colocar?", "Quantos quiser enquanto a assinatura estiver ativa: etapas de campeonato, trilhas e encontros do seu moto clube ou federação."),
           ("Em quanto tempo o evento aparece?", "A equipe da Raptor confere os dados e publica em até 2 dias úteis depois do pagamento."),
           ("O que aparece no anúncio?", "Nome, data, cidade e estado, modalidade, descrição curta, link de inscrição e o selo de organizador parceiro."),
           ("Posso mudar a data depois?", "Pode. É só chamar no WhatsApp que a gente atualiza.")]
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
    main = (f'<section class="band img" style="--bg:url(/img/anuncie.jpg)"><div class="wrap"><p class="kick">Para organizadores</p>'
            f'<h1>Coloque seu evento no Calendário Raptor</h1><p class="lede">Quem procura trilha, enduro ou motocross no seu estado vai encontrar o seu evento. '
            f'Por R$ {p} por mês.</p><a class="btn" href="#form">Anunciar meu evento</a></div></section>'
            f'<div class="wrap"><section class="plan"><div class="price"><p class="kick">Plano organizador</p><p class="v"><small>R$</small>{p}<small>/mês</small></p>'
            f'<p>Cancele quando quiser.</p></div><ul class="incl">'
            f'<li><b>Eventos ilimitados</b> enquanto a assinatura estiver ativa</li>'
            f'<li><b>Página do seu estado</b> no Google: “eventos off-road em …”</li>'
            f'<li><b>Selo de organizador parceiro</b> e destaque no topo do calendário</li>'
            f'<li><b>Link direto</b> para a inscrição e o WhatsApp do evento</li>'
            f'<li><b>Aparece no blog</b>, na faixa “Próximos eventos” de cada artigo</li></ul></section>'
            f'<section class="steps"><h2>Como funciona</h2><ol><li><b>Preencha</b> os dados do evento aqui embaixo.</li>'
            f'<li><b>Pague</b> a assinatura de R$ {p} pelo Mercado Pago.</li><li><b>Pronto:</b> a gente confere e publica em até 2 dias úteis.</li></ol></section>'
            f'<section class="formbox" id="form"><h2>Dados do evento</h2>'
            f'<form id="anuncie" data-wa="{CFG["whatsapp"]}"><div class="fg">'
            f'<label class="w2">Nome do evento<input id="a-nome" name="nome" required maxlength="120" placeholder="Ex.: 5ª Trilha dos Amigos"></label>'
            f'<label>Modalidade<select id="a-tipo" name="tipo" required>{tipos}</select></label>'
            f'<label>Data de início<input id="a-ini" name="inicio" type="date" required></label>'
            f'<label>Data de término<input id="a-fim" name="fim" type="date"></label>'
            f'<label>Cidade<input id="a-cidade" name="cidade" required maxlength="80"></label>'
            f'<label>Estado<select id="a-uf" name="uf" required>{ufs}</select></label>'
            f'<label class="w2">Link de inscrição ou Instagram<input id="a-link" name="link" type="url" required placeholder="https://"></label>'
            f'<label>Organizador (moto clube, federação…)<input id="a-org" name="organizador" required maxlength="80"></label>'
            f'<label>WhatsApp do organizador<input id="a-wa" name="whatsapp" type="tel" required inputmode="tel" placeholder="(47) 99999-9999"></label>'
            f'<label class="w2">Descrição curta<textarea id="a-desc" name="descricao" maxlength="300" rows="3" placeholder="Percurso, nível, valor da inscrição, o que inclui"></textarea></label>'
            f'</div><label class="ck"><input id="a-ok" type="checkbox" required> Confirmo que sou organizador ou tenho autorização para divulgar este evento.</label>'
            f'<button class="btn" type="submit">Enviar pelo WhatsApp</button>{pay}</form></section>'
            f'<section class="faq"><h2>Perguntas frequentes</h2>{"".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faq)}</section></div>'
            f'<script src="/js/anuncie.js" defer></script>')
    return page(f"Anuncie seu evento off-road por R$ {p}/mês | Calendário Raptor",
                "Organizadores de trilhas, enduros e motocross: coloquem seus eventos no Calendário Raptor, da Raptor Racing, por R$ " + p + " por mês.",
                "/anuncie/", main, og="/img/anuncie.jpg", ld=[faq_ld], nav="anuncie")

def write(rel, txt):
    f = OUT / rel; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(txt)

if __name__ == "__main__":
    if OUT.exists(): shutil.rmtree(OUT)
    shutil.copytree(ROOT / "static", OUT)
    ALL = sorted((parse(f) for f in (SRC / "posts").glob("*.md")), key=lambda p: p["date"], reverse=True)
    if not DRAFTS: ALL = [p for p in ALL if not p["draft"]]
    write("index.html", home(ALL))
    for k in CATS:
        ps = [p for p in ALL if p["cat"] == k]
        if ps: write(f"categoria/{k}/index.html", listing(ps, k))
    for p in ALL: write(f'{p["slug"]}/index.html', article(p, [o for o in ALL if o is not p]))
    write("calendario/index.html", agenda())
    for u in UFS: write(f"calendario/{u.lower()}/index.html", agenda(u))
    write("anuncie/index.html", anuncie())
    ufs_on = [u for u in UFS if any(e["uf"] == u for e in UPCOMING)]
    urls = [("/", None), ("/calendario/", None), ("/anuncie/", None)] + [(f'/{p["slug"]}/', p["date"]) for p in ALL] \
         + [(f"/categoria/{k}/", None) for k in CATS if any(p["cat"] == k for p in ALL)] + [(f"/calendario/{u.lower()}/", None) for u in ufs_on]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
          + "".join(f"<url><loc>{BASE}{u}</loc>{f'<lastmod>{d.isoformat()}</lastmod>' if d else ''}</url>" for u, d in urls) + "</urlset>\n")
    items = "".join(f'<item><title>{esc(p["title"])}</title><link>{BASE}/{p["slug"]}/</link><guid>{BASE}/{p["slug"]}/</guid>'
                    f'<pubDate>{dt.datetime.combine(p["date"], dt.time(9)).strftime("%a, %d %b %Y %H:%M:%S -0300")}</pubDate>'
                    f'<description>{esc(p["desc"])}</description></item>' for p in ALL)
    write("rss.xml", f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Blog Raptor Racing</title><link>{BASE}/</link>'
          f'<description>Motocross, trilha, enduro e calendário de eventos off-road</description><language>pt-BR</language>{items}</channel></rss>\n')
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    write("404.html", page("Página não encontrada | Blog Raptor Racing", "Página não encontrada.", "/404",
          '<section class="band"><div class="wrap"><p class="kick">Erro 404</p><h1>Saiu da pista</h1><p class="lede">Essa página não existe.</p>'
          '<a class="btn" href="/">Voltar ao blog</a></div></section>', noindex=True))
    print(f"{len(ALL)} posts, {len(UPCOMING)} eventos futuros, {len(ufs_on)} estados com eventos → {OUT}")
