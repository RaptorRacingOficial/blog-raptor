#!/usr/bin/env python3
"""Gera o blog estático da Raptor Racing.

Posts: src/posts/AAAA-MM-DD-slug.md com cabeçalho entre linhas '---'.
Produto no texto:  [[produto:chave]] vira um cartão; [texto](produto:chave) vira link.
Chaves em src/products.json.
Uso: python3 build.py [--base https://blog.raptorracing.com.br] [--drafts]
"""
import json, re, shutil, sys, html, datetime as dt
from pathlib import Path
import markdown

ROOT = Path(__file__).parent
SRC, OUT = ROOT / "src", ROOT / "dist"
STORE = "https://www.raptorracing.com.br"
CDN = "https://images.tcdn.com.br/img/img_prod/1361472/"
BASE = "https://blog.raptorracing.com.br"
args = sys.argv[1:]
if "--base" in args: BASE = args[args.index("--base") + 1].rstrip("/")
DRAFTS = "--drafts" in args
PRODS = json.loads((SRC / "products.json").read_text())
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
CATS = {"competicoes": "Competições", "trilha": "Trilha e enduro", "equipamento": "Equipamento", "manutencao": "Manutenção"}

def esc(s): return html.escape(s, quote=True)
def data_br(d): return f"{d.day} de {MESES[d.month-1]} de {d.year}"
def plink(key, camp):
    return f"{STORE}{PRODS[key]['url']}?utm_source=blog&utm_medium=artigo&utm_campaign={camp}"
def pimg(key): return CDN + PRODS[key]["img"]

def parse(path):
    raw = path.read_text()
    _, head, body = raw.split("---", 2)
    meta = {}
    for line in head.strip().splitlines():
        k, v = line.split(":", 1); meta[k.strip()] = v.strip()
    m = re.match(r"(\d{4}-\d{2}-\d{2})-(.+)\.md", path.name)
    meta["date"] = dt.date.fromisoformat(m.group(1)); meta["slug"] = m.group(2)
    meta["produtos"] = [p.strip() for p in meta.get("produtos", "").split(",") if p.strip()]
    meta["body"] = body.strip()
    meta["draft"] = meta.get("status", "publicado") == "rascunho"
    return meta

def render_body(p):
    camp = p["slug"]
    def card(m):
        k, nota = m.group(1), (m.group(2) or "").strip()
        pr = PRODS[k]
        return (f'<a class="prod" href="{plink(k, camp)}"><div class="pi"><img src="{pimg(k)}" alt="{esc(pr["nome"])}" '
                f'width="300" height="300" loading="lazy"></div><div><small>Na Raptor</small><b>{esc(pr["nome"])}</b>'
                f'<span>{esc(nota)}</span><em>Ver na loja</em></div></a>')
    cards = []
    def hold(m):
        cards.append(card(m)); return f"\n\nRTPRODCARD{len(cards)-1}\n\n"
    txt = re.sub(r"\[\[produto:([\w-]+)(?:\|([^\]]*))?\]\]", hold, p["body"])
    txt = re.sub(r"\]\(produto:([\w-]+)\)", lambda m: f"]({plink(m.group(1), camp)})", txt)
    out = markdown.markdown(txt, extensions=["tables", "smarty"])
    return re.sub(r"<p>RTPRODCARD(\d+)</p>", lambda m: cards[int(m.group(1))], out)

def minutos(p): return max(2, round(len(re.sub(r"<[^>]+>", " ", p["body"]).split()) / 200))

def page(title, desc, path, main, *, img=None, ld=None, kind="website"):
    url = f"{BASE}{path}"
    og = (img if img.startswith("http") else f"{BASE}/img/{img}") if img else f"{BASE}/img/capa.jpg"
    lds = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in (ld or []))
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}"><meta name="theme-color" content="#0b0b0b">
<meta property="og:type" content="{kind}"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{og}"><meta property="og:locale" content="pt_BR"><meta property="og:site_name" content="Blog Raptor Racing">
<meta name="twitter:card" content="summary_large_image">
<link rel="alternate" type="application/rss+xml" title="Blog Raptor Racing" href="{BASE}/rss.xml">
<link rel="preload" href="/css/fonts/archivo-larga.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/css/blog.css">{lds}
</head><body><a class="skip" href="#conteudo">Pular para o conteúdo</a>
<header class="top"><div class="wrap"><a class="brand" href="/"><b>Raptor Racing</b><span>Blog</span></a>
<nav class="nav" aria-label="Principal">{''.join(f'<a href="/categoria/{k}/">{v}</a>' for k, v in CATS.items() if k in USED)}
<a class="shop" href="{STORE}/?utm_source=blog&utm_medium=menu">Loja</a></nav></div></header>
<main id="conteudo">{main}</main>
<footer class="foot"><div class="wrap"><div class="row"><div><b>Raptor Racing</b>Equipamento de motocross, trilha e enduro.<br>Loja física em Camboriú, SC.</div>
<ul><li><a href="{STORE}/?utm_source=blog&utm_medium=rodape">Loja online</a></li><li><a href="/rss.xml">RSS</a></li>
</ul></div>
<div class="legal">Raptor Racing Factory Parts - CNPJ 16.603.538/0001-20</div></div></footer>
</body></html>"""

def img_url(p, w):
    i = p["img"]
    return f"{i}?w={w}&q=75&auto=format&fit=crop" if i.startswith("http") else f"/img/{i}"

def card_html(p, tag="h3", big=False):
    cls = "card feat" if big else "card"
    inner = (f'<div class="ph"><img src="{img_url(p, 1200 if big else 700)}" alt="{esc(p.get("alt", p["title"]))}" loading="{"eager" if big else "lazy"}"></div>'
             f'<div><div class="meta"><span class="c">{CATS[p["cat"]]}</span><span>{data_br(p["date"])}</span></div>'
             f'<{tag}>{esc(p["title"])}</{tag}><p>{esc(p["desc"])}</p>{"<span class=more>Ler artigo</span>" if big else ""}</div>')
    return f'<a class="{cls}" href="/{p["slug"]}/">{inner}</a>'

def listing(posts, title, desc, path, h1, kick, cur=None):
    cats = "".join(f'<a href="/categoria/{k}/"{" aria-current=page" if k == cur else ""}>{v}</a>'
                   for k, v in CATS.items() if any(p["cat"] == k for p in ALL))
    main = (f'<section class="mast"><div class="wrap"><p class="kick">{kick}</p><h1>{esc(h1)}</h1><p>{esc(desc)}</p>'
            f'<div class="cats"><a href="/"{" aria-current=page" if cur is None else ""}>Tudo</a>{cats}</div></div></section><div class="wrap">')
    if posts:
        main += card_html(posts[0], "h2", big=True)
        if posts[1:]: main += '<div class="grid">' + "".join(card_html(p) for p in posts[1:]) + "</div>"
    main += "</div>"
    ld = [{"@context": "https://schema.org", "@type": "Blog", "name": "Blog Raptor Racing", "url": BASE + "/",
           "publisher": {"@type": "Organization", "name": "Raptor Racing", "url": STORE}, "inLanguage": "pt-BR"}]
    return page(title, desc, path, main, ld=ld)

def article(p, others):
    body = render_body(p)
    gear = "".join(f'<a class="gp" href="{plink(k, p["slug"])}"><div class="pi"><img src="{pimg(k)}" alt="{esc(PRODS[k]["nome"])}" loading="lazy" width="300" height="300"></div>'
                   f'<b>{esc(PRODS[k]["nome"])}</b><span>Ver na loja</span></a>' for k in p["produtos"][:4])
    url = f'{BASE}/{p["slug"]}/'
    ld = [{"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "description": p["desc"],
           "image": img_url(p, 1600), "datePublished": p["date"].isoformat(), "dateModified": p["date"].isoformat(),
           "inLanguage": "pt-BR", "mainEntityOfPage": url, "articleSection": CATS[p["cat"]],
           "author": {"@type": "Organization", "name": "Equipe Raptor Racing", "url": STORE},
           "publisher": {"@type": "Organization", "name": "Raptor Racing", "url": STORE}},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Blog", "item": BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": CATS[p["cat"]], "item": f'{BASE}/categoria/{p["cat"]}/'},
              {"@type": "ListItem", "position": 3, "name": p["title"], "item": url}]}]
    main = (f'<article><div class="wrap"><header class="art-head"><div class="crumbs"><a href="/">Blog</a> / <a href="/categoria/{p["cat"]}/">{CATS[p["cat"]]}</a></div>'
            f'<p class="kick">{CATS[p["cat"]]}</p><h1>{esc(p["title"])}</h1><p class="lede">{esc(p["desc"])}</p>'
            f'<div class="byline"><span>Equipe Raptor Racing</span><time datetime="{p["date"].isoformat()}">{data_br(p["date"])}</time><span>{minutos(p)} min de leitura</span></div></header>'
            f'<div class="hero-ph"><img src="{img_url(p, 2000)}" alt="{esc(p.get("alt", p["title"]))}" fetchpriority="high"></div>'
            + (f'<p class="credit">Foto: <a href="{p["credito"].split("|")[1]}?utm_source=raptor_racing_blog&utm_medium=referral">{esc(p["credito"].split("|")[0])}</a> / Unsplash</p>' if p.get("credito") else "")
            + f'<div class="body">{body}</div></div>'
            + (f'<section class="gear"><div class="wrap"><h2>Equipamento citado</h2><div class="gear-grid">{gear}</div></div></section>' if gear else "")
            + "</article>"
            + (f'<section class="next"><div class="wrap"><h2>Leia também</h2><div class="grid">{"".join(card_html(o) for o in others[:3])}</div></div></section>' if others else ""))
    return page(f'{p["title"]} | Blog Raptor Racing', p["desc"], f'/{p["slug"]}/', main, img=img_url(p, 1200), ld=ld, kind="article")

def write(rel, txt):
    f = OUT / rel; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(txt)

if __name__ == "__main__":
    if OUT.exists(): shutil.rmtree(OUT)
    shutil.copytree(ROOT / "static", OUT)
    ALL = sorted((parse(f) for f in (SRC / "posts").glob("*.md")), key=lambda p: p["date"], reverse=True)
    if not DRAFTS: ALL = [p for p in ALL if not p["draft"]]
    USED = {p["cat"] for p in ALL}
    write("index.html", listing(ALL, "Blog Raptor Racing | Motocross, trilha e enduro",
          "Notícias, guias e dicas de equipamento para quem anda de moto na terra. Feito pela Raptor Racing, de Camboriú (SC).",
          "/", "Terra, pista e trilha", "Blog Raptor Racing"))
    for k, v in CATS.items():
        ps = [p for p in ALL if p["cat"] == k]
        if ps: write(f"categoria/{k}/index.html", listing(ps, f"{v} | Blog Raptor Racing", f"Artigos de {v.lower()} do Blog Raptor Racing.",
                     f"/categoria/{k}/", v, "Categoria", cur=k))
    for p in ALL: write(f'{p["slug"]}/index.html', article(p, [o for o in ALL if o is not p]))
    urls = [("/", ALL[0]["date"] if ALL else dt.date.today())] + [(f'/{p["slug"]}/', p["date"]) for p in ALL] \
         + [(f"/categoria/{k}/", None) for k in CATS if any(p["cat"] == k for p in ALL)]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
          + "".join(f"<url><loc>{BASE}{u}</loc>{f'<lastmod>{d.isoformat()}</lastmod>' if d else ''}</url>" for u, d in urls) + "</urlset>\n")
    items = "".join(f'<item><title>{esc(p["title"])}</title><link>{BASE}/{p["slug"]}/</link><guid>{BASE}/{p["slug"]}/</guid>'
                    f'<pubDate>{dt.datetime.combine(p["date"], dt.time(9)).strftime("%a, %d %b %Y %H:%M:%S -0300")}</pubDate>'
                    f'<description>{esc(p["desc"])}</description></item>' for p in ALL)
    write("rss.xml", f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Blog Raptor Racing</title><link>{BASE}/</link>'
          f'<description>Motocross, trilha e enduro</description><language>pt-BR</language>{items}</channel></rss>\n')
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    write("404.html", page("Página não encontrada | Blog Raptor Racing", "Página não encontrada.", "/404",
          '<section class="mast"><div class="wrap"><p class="kick">Erro 404</p><h1>Saiu da pista</h1><p>Essa página não existe. <a href="/">Voltar ao blog</a>.</p></div></section>'))
    print(f"{len(ALL)} posts gerados em {OUT}")
