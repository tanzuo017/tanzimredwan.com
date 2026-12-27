#!/usr/bin/env python3
"""Writes the text from content.json into the pages, so search engines can read it without JavaScript.

Run after editing content.json:  python3 build.py
Updates: index.html (between the build: markers), press/index.html, robots.txt, sitemap.xml
"""
import datetime
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
SITE = "https://tanzimredwan.com/"
Q2 = "https://projectq2.com/"
PERSON, ORG = SITE + "#person", Q2 + "#organization"

data = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
seo, press = data["seo"], data["press"]
links = [l for l in data["links"] if l.get("url")]


def esc(s):
    return html.escape(str(s), quote=True).replace("&#x27;", "&#39;")


# inline() and md() mirror the functions of the same name in index.html.
def inline(s):
    def link(m):
        ext = ' target="_blank" rel="noopener"' if m[2].startswith("http") else ""
        return f'<a href="{m[2]}"{ext}>{m[1]}</a>'

    s = re.sub(r"\[([^\]]+)\]\(((?:https?://|mailto:|#)[^\s)]+)\)", link, esc(s))
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(^|[^*])\*([^*\n]+)\*", r"\1<em>\2</em>", s)
    return s.replace("\n", "<br>")


def md(text):
    out = []
    for b in re.split(r"\n{2,}", text.strip()):
        if b.startswith("## "):
            out.append(f"<h2>{inline(b[3:])}</h2>")
        elif b.startswith("> "):
            out.append("<blockquote>" + inline(re.sub(r"(?m)^> ?", "", b)) + "</blockquote>")
        elif b.startswith("- "):
            items = re.split(r"\n(?=- )", b)
            out.append("<ul>" + "".join(f"<li>{inline(i[2:])}</li>" for i in items) + "</ul>")
        else:
            out.append(f"<p>{inline(b)}</p>")
    return "".join(out)


def about_html():
    h = f'<section class="prose">{md(data["about"])}</section>'
    if links:
        h += '<hr class="rule"><div class="links">' + "".join(
            f'<a href="{esc(l["url"])}" target="_blank" rel="noopener">{esc(l["label"])}</a>' for l in links
        ) + "</div>"
    return h


def drop_empty(d):
    return {k: v for k, v in d.items() if v}


def json_ld(page):
    person = drop_empty({
        "@type": "Person", "@id": PERSON, "name": "Tanzim Redwan", "alternateName": seo.get("alternateName"),
        "url": SITE, "description": seo["description"], "jobTitle": "Founder", "worksFor": {"@id": ORG},
        "award": "International Children's Peace Prize, Top 30 Finalist",
        "sameAs": [l["url"] for l in links] + seo.get("sameAs", []),
    })
    graph = [
        person,
        {"@type": "Organization", "@id": ORG, "name": "Project Q2", "url": Q2, "founder": {"@id": PERSON}},
        {"@type": "WebSite", "@id": SITE + "#website", "url": SITE, "name": "Tanzim Redwan", "publisher": {"@id": PERSON}},
    ]
    if page == "home":
        graph.append({"@type": "ProfilePage", "@id": SITE + "#page", "url": SITE, "name": seo["title"],
                      "isPartOf": {"@id": SITE + "#website"}, "mainEntity": {"@id": PERSON}})
    else:
        articles = [drop_empty({
            "@type": "NewsArticle", "headline": a["title"], "url": a["url"], "datePublished": a.get("date"),
            "inLanguage": a.get("lang", "en"), "publisher": {"@type": "Organization", "name": a["outlet"]},
            "about": {"@id": PERSON}}) for a in press["articles"]]
        papers = [{
            "@type": "ScholarlyArticle", "headline": p["title"], "url": p["url"], "datePublished": p["date"],
            "isPartOf": {"@type": "CreativeWork" if p.get("conference") else "Periodical", "name": p["journal"]},
            "author": [{"@id": PERSON} if n == "Tanzim Redwan" else {"@type": "Person", "name": n} for n in p["authors"]],
        } for p in press["papers"]]
        graph.append({"@type": "CollectionPage", "@id": SITE + "press/#page", "url": SITE + "press/",
                      "name": "Press | Tanzim Redwan", "isPartOf": {"@id": SITE + "#website"},
                      "about": {"@id": PERSON}, "hasPart": articles + papers})
    body = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)
    return body.replace("</", "<\\/")


def head(title, desc, url, page):
    kind = "profile" if page == "home" else "website"
    return f"""<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{kind}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="Tanzim Redwan">
<meta name="twitter:card" content="summary">
<script type="application/ld+json">
{json_ld(page)}
</script>
"""


def fill(text, name, content):
    pattern = rf"(<!-- build:{name} -->).*?(<!-- /build:{name} -->)"
    text, n = re.subn(pattern, lambda m: m[1] + content + m[2], text, flags=re.S)
    if n != 1:
        raise SystemExit(f"index.html: expected one build:{name} marker pair, found {n}")
    return text


def row(item, source):
    lang = f' lang="{esc(item["lang"])}"' if item.get("lang") else ""
    year = f'<span class="y">{esc(item["date"][:4])}</span>' if item.get("date") else ""
    return (f'      <li><a href="{esc(item["url"])}" target="_blank" rel="noopener"><span><span class="t"{lang}>'
            f'{esc(item["title"])}</span><span class="o">{esc(source)}</span></span>{year}</a></li>')


def press_html(index):
    icon = re.search(r'<link rel="icon".*?>\n', index)[0]
    fonts = "".join(re.findall(r'<link rel="(?:preconnect|stylesheet)" href="https://fonts.*?>\n', index))
    articles = "\n".join(row(a, a["outlet"]) for a in press["articles"])
    papers = "\n".join(row(p, p["journal"]) for p in press["papers"])
    desc = "News coverage, published research and a short bio of Tanzim Redwan, founder of Project Q2."
    return f"""<!doctype html>
<html lang="en">
<!-- Made by build.py from content.json. Edit content.json, not this file. -->
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
{head("Press | Tanzim Redwan", desc, SITE + "press/", "press")}{icon}{fonts}<link rel="stylesheet" href="../style.css">
</head>
<body>
<div class="wrap">
  <header>
    <a class="name" href="../">Tanzim Redwan</a>
    <nav aria-label="Main">
      <a href="../">about</a>
      <a href="./" aria-current="page">press</a>
      <a href="../#notes">notes</a>
    </nav>
  </header>
  <main>
    <h1 class="label">Press</h1>
    <section class="prose">{md(press["bio"])}</section>
    <hr class="rule">
    <h2 class="label">In the news</h2>
    <ul class="list">
{articles}
    </ul>
    <hr class="rule">
    <h2 class="label">Published research</h2>
    <ul class="list">
{papers}
    </ul>
  </main>
</div>
</body>
</html>
"""


index_path = ROOT / "index.html"
index = index_path.read_text(encoding="utf-8")
index = fill(index, "head", "\n" + head(seo["title"], seo["description"], SITE, "home"))
index = fill(index, "about", about_html())
index_path.write_text(index, encoding="utf-8")

(ROOT / "press").mkdir(exist_ok=True)
(ROOT / "press/index.html").write_text(press_html(index), encoding="utf-8")
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n", encoding="utf-8")
today = datetime.date.today().isoformat()
urls = "".join(f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in (SITE, SITE + "press/"))
(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n', encoding="utf-8")
print("Updated index.html, press/index.html, robots.txt and sitemap.xml")
