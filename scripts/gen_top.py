#!/usr/bin/env python3
"""Generează paginile publice de top din data/restaurants.json.

Rulare (din rădăcina repo-ului):  python3 scripts/gen_top.py
Rezultat: top/ (pagina principală, câte o pagină pe preparat, câte una pe județ) + sitemap.xml.
Se rulează din nou după orice modificare în data/restaurants.json.
"""
import datetime
import html
import json
import pathlib
import shutil
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "/mamacebun-site/"
SITE = "https://puiutpavel-dot.github.io" + BASE
APP_ID = "6817487680"
APP_URL = f"https://apps.apple.com/ro/app/id{APP_ID}"
MAIL = "danieldraghicioiu@gmail.com"
SUBTITLE = "Bazat pe gusturile și percepțiile consumatorilor"

DISHES = {
    "mici": dict(slug="mici", name="mici", cap="Mici", emoji="🌭", cls="mici",
                 best="Cei mai buni mici", where="mici"),
    "papanasi": dict(slug="papanasi", name="papanași", cap="Papanași", emoji="🍩", cls="papanasi",
                     best="Cei mai buni papanași", where="papanași"),
    "ciorba_de_burta": dict(slug="ciorba-de-burta", name="ciorbă de burtă", cap="Ciorbă de burtă",
                            emoji="🍲", cls="ciorba", best="Cea mai bună ciorbă de burtă",
                            where="ciorbă de burtă"),
}
KINDS = {"restaurant": "Restaurant", "berarie": "Berărie", "terasa": "Terasă", "crama": "Cramă",
         "carmangerie": "Carmangerie", "bistro": "Bistro"}
MONTHS = ["ianuarie", "februarie", "martie", "aprilie", "mai", "iunie", "iulie", "august",
          "septembrie", "octombrie", "noiembrie", "decembrie"]

e = html.escape


def slugify(s):
    s = unicodedata.normalize("NFKD", s.replace("ș", "s").replace("ț", "t"))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return "-".join("".join(c if c.isalnum() else " " for c in s).split())


def in_county(county):
    return "din București" if county == "București" else f"din județul {county}"


def fmt(score):
    return f"{score:.1f}".replace(".", ",")


def score_of(r, dish):
    for x in r.get("ratings", []):
        if x["dish"] == dish and x.get("score") is not None:
            return x["score"]
    return None


def dishes_of(r):
    return list(r.get("specialties", [])) + [d for d in r.get("menuOnly", []) if d not in r.get("specialties", [])]


def ranked(venues, dish):
    """Aceeași departajare ca în aplicație: scor desc → nu doar-în-meniu → rang în specialități → alfabetic."""
    def key(r):
        s = score_of(r, dish)
        spec = r.get("specialties", [])
        return (-(s if s is not None else -1), dish in r.get("menuOnly", []),
                spec.index(dish) if dish in spec else 99, r["name"].lower())
    return sorted([r for r in venues if dish in dishes_of(r)], key=key)


def has_photo(r, dish):
    return any(p.get("dish") == dish for p in r.get("photos", []))


def own_photo(r, dish):
    """Pe web afișăm doar pozele găzduite pe site-ul nostru (cele trimise de localuri)."""
    for p in r.get("photos", []):
        if p.get("dish") == dish and p["url"].startswith(SITE):
            return p
    return None


def detail(r, dish):
    for x in r.get("dishDetails", []) or []:
        if x["dish"] == dish:
            return x
    return {}


def card(r, dish, pos=None, show_county=False):
    d = DISHES[dish]
    s = score_of(r, dish)
    p = own_photo(r, dish)
    det = detail(r, dish)
    place = r["city"] + (f", {r['county']}" if show_county and r["county"] != r["city"] else "")
    out = [f'<article class="venue {d["cls"]}">']
    if p:
        out.append(f'<img loading="lazy" src="{e(p["url"])}" alt="{e(p.get("caption") or d["cap"])} – {e(r["name"])}, {e(r["city"])}">')
    out.append('<div class="body"><div class="head">')
    if pos:
        out.append(f'<span class="pos">{pos}</span>')
    out.append(f'<h3>{e(r["name"])}</h3>')
    if s is not None:
        out.append(f'<span class="score" title="{SUBTITLE}">{fmt(s)}</span>')
    out.append("</div>")
    out.append(f'<p class="where">{KINDS.get(r.get("kind"), "Local")} · {e(place)}</p>')
    out.append(f'<p class="addr">{e(r["address"])}</p>')
    tags = [t for t in det.get("tags") or []]
    if tags:
        out.append('<p class="tags">' + "".join(f"<span>{e(t)}</span>" for t in tags) + "</p>")
    if det.get("note"):
        out.append(f'<p class="note">{e(det["note"])}</p>')
    if dish in r.get("menuOnly", []):
        out.append('<p class="note">Preparatul este în meniu, dar nu e specialitatea casei.</p>')
    if r.get("openingHours"):
        out.append(f'<p class="hours">🕒 {e(r["openingHours"])}</p>')
    links = [f'<a href="https://www.google.com/maps/search/?api=1&amp;query={r["latitude"]},{r["longitude"]}" rel="noopener">Arată pe hartă</a>']
    if r.get("phone"):
        links.append(f'<a href="tel:{e(r["phone"].replace(" ", ""))}">{e(r["phone"])}</a>')
    out.append('<p class="actions">' + "".join(links) + "</p>")
    out.append("</div></article>")
    return "".join(out)


def county_card(r, pos):
    ds = [d for d in DISHES if d in dishes_of(r)]
    best = max(ds, key=lambda d: score_of(r, d) or 0)
    p = next((own_photo(r, d) for d in ds if own_photo(r, d)), None)
    out = [f'<article class="venue {DISHES[best]["cls"]}">']
    if p:
        out.append(f'<img loading="lazy" src="{e(p["url"])}" alt="{e(p.get("caption") or r["name"])} – {e(r["name"])}, {e(r["city"])}">')
    out.append(f'<div class="body"><div class="head"><span class="pos">{pos}</span><h3>{e(r["name"])}</h3></div>')
    out.append(f'<p class="where">{KINDS.get(r.get("kind"), "Local")} · {e(r["city"])}</p>')
    out.append('<p class="dishes">' + "".join(
        f'<span class="{DISHES[d]["cls"]}">{DISHES[d]["emoji"]} {DISHES[d]["cap"]}'
        + (f' <b>{fmt(score_of(r, d))}</b>' if score_of(r, d) is not None else "") + "</span>" for d in ds) + "</p>")
    out.append(f'<p class="addr">{e(r["address"])}</p>')
    if r.get("summary"):
        out.append(f'<p class="note">{e(r["summary"])}</p>')
    for d in ds:
        det = detail(r, d)
        bits = list(det.get("tags") or []) + ([det["note"]] if det.get("note") else [])
        if bits:
            out.append(f'<p class="note"><strong>{DISHES[d]["cap"]}:</strong> {e("; ".join(bits))}</p>')
    if r.get("openingHours"):
        out.append(f'<p class="hours">🕒 {e(r["openingHours"])}</p>')
    links = [f'<a href="https://www.google.com/maps/search/?api=1&amp;query={r["latitude"]},{r["longitude"]}" rel="noopener">Arată pe hartă</a>']
    if r.get("phone"):
        links.append(f'<a href="tel:{e(r["phone"].replace(" ", ""))}">{e(r["phone"])}</a>')
    out.append('<p class="actions">' + "".join(links) + "</p></div></article>")
    return "".join(out)


def cta():
    return (f'<aside class="cta"><div><strong>Ai iPhone? Ia topul cu tine.</strong>'
            f'<span>Hartă cu toate localurile, „Lângă mine”, Traseul meu și note date de cei care au mâncat acolo.</span></div>'
            f'<a class="btn" href="{APP_URL}">Descarcă din App Store</a></aside>')


def page(path, title, desc, body, items=None, crumbs=None):
    url = SITE + path
    ld = []
    if items:
        ld.append({"@context": "https://schema.org", "@type": "ItemList", "name": title,
                   "itemListElement": [
                       {"@type": "ListItem", "position": i + 1,
                        "item": {"@type": "Restaurant", "name": r["name"],
                                 "address": {"@type": "PostalAddress", "streetAddress": r["address"],
                                             "addressLocality": r["city"], "addressRegion": r["county"],
                                             "addressCountry": "RO"}}}
                       for i, r in enumerate(items)]})
    if crumbs:
        ld.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + p}
            for i, (n, p) in enumerate(crumbs)]})
    nav = ""
    if crumbs:
        nav = '<nav class="crumbs">' + " › ".join(
            f'<a href="{BASE}{p}">{e(n)}</a>' for n, p in crumbs[:-1]) + f" › <span>{e(crumbs[-1][0])}</span></nav>"
    doc = f"""<!doctype html>
<html lang="ro">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} | Mamă, ce Bun!</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta name="apple-itunes-app" content="app-id={APP_ID}">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="ro_RO">
<link rel="stylesheet" href="{BASE}style.css">
<link rel="stylesheet" href="{BASE}top/top.css">
{"".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)}
</head>
<body class="top">
<main>
<header><a class="brand" href="{BASE}top/"><span class="logo">🌭🍩🍲</span><span>Mamă, ce Bun!</span></a></header>
{nav}
{body}
<footer>
<p>Clasamente bazate pe gusturile și percepțiile consumatorilor. Note la {STAMP}.</p>
<p>Știi un loc bun care lipsește sau ai un local și vrei să apari? Scrie-ne la <a href="mailto:{MAIL}">{MAIL}</a>.</p>
<p><a href="{BASE}">Suport</a> · <a href="{BASE}privacy.html">Confidențialitate</a> · <a href="{BASE}terms.html">Termeni</a> · © 2026 Mamă, ce Bun!</p>
</footer>
</main>
</body>
</html>
"""
    out = ROOT / path / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    PAGES.append(path)


def county_links(counties, dish=None):
    return '<ul class="counties">' + "".join(
        f'<li><a href="{BASE}top/judet/{slugify(c)}/{""}">{e(c)}'
        f'<small>{n}</small></a></li>' for c, n in counties) + "</ul>"


def main():
    venues = json.loads((ROOT / "data/restaurants.json").read_text(encoding="utf-8"))
    counties = sorted({r["county"] for r in venues}, key=lambda c: (c != "București", slugify(c)))
    shutil.rmtree(ROOT / "top", ignore_errors=True)
    (ROOT / "top").mkdir()
    (ROOT / "top/top.css").write_text(CSS, encoding="utf-8")

    # --- pagini pe preparat (Top 10 național) ---
    tops = {}
    for dish, d in DISHES.items():
        allr = ranked(venues, dish)
        top = [r for r in allr if has_photo(r, dish) and score_of(r, dish) is not None][:10]
        tops[dish] = top
        per_county = [(c, sum(1 for r in allr if r["county"] == c)) for c in counties]
        per_county = [(c, n) for c, n in per_county if n]
        title = f'{d["best"]} din România: Top 10'
        body = (f'<h1><span>{d["emoji"]}</span> {e(title)}</h1>'
                f'<p class="lead">Unde mănânci {d["where"]} ca la carte: cele mai bine notate {len(top)} localuri din țară, '
                f'din {len(allr)} câte avem pe hartă.</p><p class="sub">{SUBTITLE}</p>'
                + '<div class="list">' + "".join(card(r, dish, i + 1, True) for i, r in enumerate(top)) + "</div>"
                + cta()
                + f'<h2>{d["cap"]} pe județe</h2><p class="muted">Alege județul ca să vezi toate localurile cu {d["where"]} de acolo.</p>'
                + county_links(per_county, dish)
                + '<h2>Alte topuri</h2><nav class="links">'
                + "".join(f'<a href="{BASE}top/{o["slug"]}/">{o["emoji"]} {o["cap"]}</a>' for k, o in DISHES.items() if k != dish)
                + "</nav>")
        page(f'top/{d["slug"]}/', title,
             f'{d["best"]} din România: top 10 localuri, cu note, adrese și program. {SUBTITLE}.',
             body, top, [("Topuri", "top/"), (d["cap"], f'top/{d["slug"]}/')])

    # --- pagini pe județ ---
    for c in counties:
        cv = [r for r in venues if r["county"] == c]
        where = in_county(c)
        title = f"Cei mai buni mici, papanași și ciorbă de burtă {where}"
        loc = where.replace("din ", "în ", 1)
        seen = sorted(cv, key=lambda r: (-max([score_of(r, d) or 0 for d in dishes_of(r)] or [0]), r["name"].lower()))
        parts = ['<div class="list">' + "".join(county_card(r, i + 1) for i, r in enumerate(seen)) + "</div>"]
        for dish, d in DISHES.items():
            n = len(ranked(cv, dish))
            if n:
                parts.append(f'<p class="more">{d["emoji"]} {n} {"local" if n == 1 else "localuri"} cu {d["where"]} {loc}. '
                             f'<a href="{BASE}top/{d["slug"]}/">Vezi Top 10 {d["name"]} din toată țara →</a></p>')
            else:
                parts.append(f'<p class="empty">{d["emoji"]} Încă nu avem pe hartă un local cu {d["where"]} {loc}. '
                             f'Știi unul bun? <a href="mailto:{MAIL}?subject=Local%20propus">Scrie-ne</a> '
                             f'sau propune-l direct din aplicație.</p>')
        cities = sorted({r["city"] for r in cv}, key=slugify)
        body = (f"<h1>{e(title)}</h1>"
                f'<p class="lead">{len(cv)} {"local" if len(cv) == 1 else "localuri"} pe hartă {loc}'
                f'{"" if cities == [c] else " (" + ", ".join(e(x) for x in cities) + ")"}, '
                f'cu note pe fiecare preparat, adresă și program.</p><p class="sub">{SUBTITLE}</p>'
                + "".join(parts) + cta()
                + "<h2>Alte județe</h2>"
                + county_links([(x, sum(1 for r in venues if r["county"] == x)) for x in counties if x != c]))
        page(f"top/judet/{slugify(c)}/", title,
             f"Unde mănânci mici, papanași și ciorbă de burtă {where}: {len(cv)} "
             f'{"local" if len(cv) == 1 else "localuri"} cu note, adrese și program. {SUBTITLE}.',
             body, seen, [("Topuri", "top/"), (c, f"top/judet/{slugify(c)}/")])

    # --- pagina principală a topurilor ---
    body = ('<h1>Unde mănânci cei mai buni mici, papanași și ciorbă de burtă din România</h1>'
            f'<p class="lead">{len(venues)} localuri din toate cele 41 de județe și din București, '
            f'cu note pe fiecare preparat.</p><p class="sub">{SUBTITLE}</p><div class="trio">')
    for dish, d in DISHES.items():
        body += (f'<a class="podium {d["cls"]}" href="{BASE}top/{d["slug"]}/"><span class="big">{d["emoji"]}</span>'
                 f'<strong>Top 10 {d["name"]}</strong><ol>'
                 + "".join(f'<li>{e(r["name"])} <em>{e(r["city"])}</em> <b>{fmt(score_of(r, dish))}</b></li>' for r in tops[dish][:3])
                 + "</ol><span class=\"go\">Vezi tot topul →</span></a>")
    body += ("</div>" + cta() + "<h2>Topuri pe județe</h2>"
             + county_links([(x, sum(1 for r in venues if r["county"] == x)) for x in counties]))
    page("top/", "Cei mai buni mici, papanași și ciorbă de burtă din România",
         f"Topuri pe preparat și pe județe: {len(venues)} localuri din toată România, cu note, adrese și program.",
         body)

    # --- sitemap + robots ---
    today = datetime.date.today().isoformat()
    urls = [""] + sorted(PAGES)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{SITE}{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls)
        + "</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n", encoding="utf-8")
    print(f"{len(PAGES)} pagini generate")


CSS = """
body.top main{max-width:860px}
.top header{margin-bottom:4px}
.brand{display:flex;align-items:center;gap:10px;text-decoration:none;color:var(--fg);font-weight:700;font-size:18px}
.brand .logo{font-size:26px}
.crumbs{font-size:14px;color:var(--muted);margin:6px 0 18px}
.top h1{font-family:Georgia,"Times New Roman",serif;font-size:clamp(26px,5vw,38px);line-height:1.15;margin:18px 0 10px;text-wrap:balance}
.top h2{font-family:Georgia,"Times New Roman",serif;font-size:24px}
.lead{font-size:18px;margin:0 0 4px}
.sub{color:var(--muted);font-size:14px;font-style:italic;margin:0 0 22px}
.list{display:grid;gap:14px}
.venue{--a:#c2410c;display:grid;grid-template-columns:150px 1fr;background:var(--card);border:1px solid var(--line);border-left:5px solid var(--a);border-radius:16px;overflow:hidden}
.venue.papanasi{--a:#db2777}.venue.ciorba{--a:#d97706}
.venue img{width:150px;height:100%;min-height:150px;object-fit:cover;display:block}
.venue .body{padding:14px 16px;grid-column:2}
.venue:not(:has(img)) .body{grid-column:1/-1}
.venue .head{display:flex;align-items:center;gap:10px}
.venue h3{margin:0;font-size:19px;flex:1;line-height:1.25}
.pos{font-family:Georgia,serif;font-size:22px;font-weight:700;color:var(--a);min-width:26px}
.score{background:var(--a);color:#fff;font-weight:700;border-radius:10px;padding:3px 10px;font-size:17px}
.venue p{margin:4px 0}
.where{color:var(--muted);font-size:14px}
.addr{font-size:15px}
.dishes span{display:inline-block;font-size:14px;font-weight:600;border:1px solid var(--line);border-radius:999px;padding:2px 10px;margin:3px 6px 3px 0}
.dishes b{color:#c2410c}.dishes .papanasi b{color:#db2777}.dishes .ciorba b{color:#d97706}
.tags span{display:inline-block;font-size:13px;border:1px solid var(--line);border-radius:999px;padding:1px 9px;margin:2px 6px 2px 0}
.note,.hours{font-size:14px;color:var(--muted)}
.actions a{display:inline-block;margin:6px 14px 0 0;font-weight:600;font-size:15px}
.cta{display:flex;align-items:center;gap:16px;justify-content:space-between;flex-wrap:wrap;background:#2b2118;color:#fffaf3;border-radius:18px;padding:18px 20px;margin:30px 0}
.cta div{flex:1;min-width:230px}
.cta strong{display:block;font-size:19px;font-family:Georgia,serif}
.cta span{font-size:14px;opacity:.85}
.btn{background:#fffaf3;color:#2b2118;text-decoration:none;font-weight:700;border-radius:999px;padding:11px 20px;white-space:nowrap}
.counties{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
.counties a{display:flex;justify-content:space-between;align-items:center;gap:8px;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:8px 12px;text-decoration:none}
.counties small{color:var(--muted)}
.empty{background:var(--card);border:1px dashed var(--line);border-radius:14px;padding:14px 16px}
.more{font-size:15px;margin-top:10px}
.trio{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}
.podium{--a:#c2410c;display:block;text-decoration:none;color:var(--fg);background:var(--card);border:1px solid var(--line);border-top:5px solid var(--a);border-radius:16px;padding:16px}
.podium.papanasi{--a:#db2777}.podium.ciorba{--a:#d97706}
.podium .big{font-size:34px;display:block}
.podium strong{font-family:Georgia,serif;font-size:20px}
.podium ol{padding-left:20px;margin:10px 0}
.podium li{margin:4px 0}
.podium em{color:var(--muted);font-style:normal;font-size:13px}
.podium b{color:var(--a)}
.podium .go{color:var(--a);font-weight:600}
@media (max-width:520px){.venue{grid-template-columns:1fr}.venue img{width:100%;height:190px}.venue .body{grid-column:1}}
"""

PAGES = []
_t = datetime.date.today()
STAMP = f"{_t.day} {MONTHS[_t.month - 1]} {_t.year}"

if __name__ == "__main__":
    main()
