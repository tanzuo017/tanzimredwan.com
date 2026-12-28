#!/usr/bin/env python3
"""Writes the text from content.json into the pages, so search engines can read it without JavaScript.

Run after editing content.json:  python3 build.py
Updates: index.html (between the build: markers), press/index.html, robots.txt, sitemap.xml
"""
import datetime
import hashlib
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
SITE = "https://tanzimredwan.com/"
Q2 = "https://projectq2.com/"
PERSON, ORG = SITE + "#person", Q2 + "#organization"
TODAY = datetime.date.today().isoformat()
# Browsers keep style.css for a week, so its address changes whenever the design does.
STYLE = "style.css?v=" + hashlib.md5((ROOT / "style.css").read_bytes()).hexdigest()[:8]

data = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
seo, press = data["seo"], data["press"]
links = [l for l in data["links"] if l.get("url")]


def esc(s):
    return html.escape(str(s), quote=True).replace("&#x27;", "&#39;")


# inline(), art(), say() and md() mirror the functions of the same name in index.html.
def inline(s):
    def link(m):
        ext = ' target="_blank" rel="noopener"' if m[2].startswith("http") else ""
        return f'<a href="{m[2]}"{ext}>{m[1]}</a>'

    s = re.sub(r"\[([^\]]+)\]\(((?:https?://|mailto:|#|press/)[^\s)]*)\)", link, esc(s))
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(^|[^*])\*([^*\n]+)\*", r"\1<em>\2</em>", s)
    return s.replace("\n", "<br>")


def art(b):
    """Pictures on the About page: [[kind | src WxH | alt | ... | caption]], with the text that sits beside the picture on the lines under it.
    kind is hero, beside, side or wide (one picture and text), pair or four (a row), or why (text only, on black). WxH is the file's size in pixels; it shows at half that."""
    end = b.index("]]\n") if "]]\n" in b else len(b) - 2
    kind, *p = [x.strip() for x in b[2:end].split(" | ")]
    first = ' fetchpriority="high"' if kind == "hero" else ' loading="lazy"'

    def panel(i):
        src, w, h = re.match(r"(\S+) (\d+)x(\d+)$", p[i]).groups()
        return (f'<div class="panel"><img src="{esc(src)}" alt="{esc(p[i + 1])}" width="{w}" height="{h}" '
                f'style="width:{int(w) / 2:g}px"{first}></div>')
    pics = "".join(panel(i) for i in range(0, len(p) - 1, 2))
    cap = f"<figcaption>{inline(p[-1])}</figcaption>" if len(p) % 2 else ""
    fig = f'<figure>{cap}<div class="panels">{pics}</div></figure>' if p else ""
    return f'<div class="art {esc(kind)}">{say(b[end + 3:])}{fig}</div>'


def say(text):
    if not text:
        return ""
    h = ""
    for line in text.split("\n"):
        if line.startswith("# "):
            h += f"<h1>{inline(line[2:])}</h1>"
        elif line.startswith("## "):
            h += f"<h2>{inline(line[3:])}</h2>"
        elif line.startswith("- "):
            h += f"<ul><li>{inline(line[2:])}</li></ul>"
        else:
            h += f"<p>{inline(line)}</p>"
    return '<div class="say">' + h.replace("</ul><ul>", "") + "</div>"


def md(text):
    out = []
    for b in re.split(r"\n{2,}", text.strip()):
        if b.startswith("[["):
            out.append(art(b))
        elif b.startswith("## "):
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
    h = f'<div class="home"><section class="prose">{md(data["about"])}</section>'
    if links:
        h += '<hr class="rule"><div class="links">' + "".join(
            f'<a href="{esc(l["url"])}" target="_blank" rel="noopener">{esc(l["label"])}</a>' for l in links
        ) + "</div>"
    return h + "</div>"


def drop_empty(d):
    return {k: v for k, v in d.items() if v}


def book_ld():
    b = press["book"]
    return {"@type": "Book", "@id": SITE + "press/#book", "name": b["title"], "url": SITE + "press/#book", "inLanguage": "en",
            "author": {"@id": PERSON}, "illustrator": {"@type": "Person", "name": "Labiba Rana"}, "datePublished": "2026",
            "publisher": {"@type": "Organization", "name": b["publisher"]["name"]}, "image": SITE + b["cover"]["src"]}


def papers_ld():
    return [{
        "@type": "ScholarlyArticle", "@id": p["url"], "headline": p["title"], "url": p["url"], "datePublished": p["date"],
        "isPartOf": {"@type": "CreativeWork" if p.get("conference") else "Periodical", "name": p["journal"]},
        "author": [{"@id": PERSON} if n == "Tanzim Redwan" else {"@type": "Person", "name": n} for n in p["authors"]],
    } for p in press["papers"]]


def json_ld(page):
    person = drop_empty({
        "@type": "Person", "@id": PERSON, "name": "Tanzim Redwan", "alternateName": seo.get("alternateName"),
        "url": SITE, "description": seo["description"], "jobTitle": "Founder", "worksFor": {"@id": ORG},
        "image": SITE + seo["image"]["src"], "nationality": {"@type": "Country", "name": "Bangladesh"},
        "award": ["International Children's Peace Prize, Top 30 Finalist", "National Public Speaking Champion"],
        "sameAs": [l["url"] for l in links] + seo.get("sameAs", []),
    })
    graph = [
        person,
        {"@type": "Organization", "@id": ORG, "name": "Project Q2", "url": Q2, "founder": {"@id": PERSON}},
        {"@type": "WebSite", "@id": SITE + "#website", "url": SITE, "name": "Tanzim Redwan", "publisher": {"@id": PERSON}},
    ]
    if page == "home":
        graph.append({"@type": "ProfilePage", "@id": SITE + "#page", "url": SITE, "name": seo["title"],
                      "description": seo["description"], "inLanguage": "en", "dateModified": TODAY,
                      "isPartOf": {"@id": SITE + "#website"}, "mainEntity": {"@id": PERSON}})
        graph.append(book_ld())
        graph += papers_ld()
    else:
        articles = [drop_empty({
            "@type": "NewsArticle", "headline": a.get("original", a["title"]), "url": a["url"], "datePublished": a.get("date"),
            "inLanguage": a.get("lang", "en"), "publisher": {"@type": "Organization", "name": a["outlet"]},
            "about": {"@id": PERSON}}) for a in press["articles"]]
        graph.append({"@type": "CollectionPage", "@id": SITE + "press/#page", "url": SITE + "press/",
                      "name": "Press | Tanzim Redwan", "isPartOf": {"@id": SITE + "#website"},
                      "about": {"@id": PERSON}, "hasPart": articles + papers_ld() + [book_ld()]})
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
<meta property="og:image" content="{SITE}{esc(seo["image"]["src"])}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(seo["image"]["alt"])}">
<meta name="twitter:card" content="summary_large_image">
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
    hreflang = f' hreflang="{esc(item["lang"])}"' if item.get("lang") else ""
    mark = f'&nbsp;({esc(item["lang"].upper())})' if item.get("lang") else ""
    year = f'<span class="y">{esc(item["date"][:4])}</span>' if item.get("date") else ""
    return (f'      <li><a href="{esc(item["url"])}" target="_blank" rel="noopener"{hreflang}><span><span class="t">'
            f'{esc(item["title"])}{mark}</span><span class="o">{esc(source)}</span></span>{year}</a></li>')


def book_html(book):
    def img(item, w, h, cls=""):
        return (f'<img{cls} src="../{esc(item["src"])}" alt="{esc(item["alt"])}" width="{w}" height="{h}" loading="lazy">')

    photo, cover, pub = book["photo"], book["cover"], book["publisher"]
    panels = "\n".join(f'      <li class="panel"><p>{esc(p["line"])}</p>{img(p, 600, 600)}</li>' for p in book["panels"])
    return f"""<section class="book" id="book" aria-labelledby="book-title">
    <h2 class="label" id="book-title">The book</h2>
    <div class="splash">
      <figure class="shot"><div class="panel">{img(photo, 1122, 1276)}</div><figcaption>{esc(photo["caption"])}</figcaption></figure>
      {img(cover, 840, 1260, ' class="cover"')}
    </div>
    <div class="blurb">
      <div class="prose">{md(book["text"])}</div>
      <img class="publisher" src="../{esc(pub["src"])}" alt="{esc(pub["name"])}" width="330" height="{pub["height"]}" loading="lazy">
    </div>
    <ol class="story">
{panels}
    </ol>
    <p class="credit">{esc(book["credit"])}</p>
    </section>"""


def press_html(index):
    icon = re.search(r'<link rel="icon".*?>\n', index)[0]
    fonts = re.search(r'<link rel="preload" href="fonts/.*?>\n', index)[0].replace('href="fonts/', 'href="../fonts/')
    articles = "\n".join(row(a, a["outlet"]) for a in press["articles"])
    papers = "\n".join(row(p, p["journal"]) for p in press["papers"])
    desc = "News coverage, published research and a short bio of Tanzim Redwan, founder of Project Q2."
    return f"""<!doctype html>
<html lang="en">
<!-- Made by build.py from content.json. Edit content.json, not this file. -->
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
{head("Press | Tanzim Redwan", desc, SITE + "press/", "press")}{icon}{fonts}<link rel="stylesheet" href="../{STYLE}">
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
    {book_html(press["book"])}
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
index = re.sub(r'href="style\.css[^"]*"', f'href="{STYLE}"', index)
index_path.write_text(index, encoding="utf-8")

(ROOT / "press").mkdir(exist_ok=True)
(ROOT / "press/index.html").write_text(press_html(index), encoding="utf-8")
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n", encoding="utf-8")
urls = ""
for page, body in ((SITE, about_html()), (SITE + "press/", book_html(press["book"]))):
    pics = "".join(f"<image:image><image:loc>{SITE}{src}</image:loc></image:image>"
                   for src in re.findall(r'src="(?:\.\./)?(images/[^"]+)"', body))
    urls += f"  <url><loc>{page}</loc><lastmod>{TODAY}</lastmod>{pics}</url>\n"
(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n{urls}</urlset>\n', encoding="utf-8")
print("Updated index.html, press/index.html, robots.txt and sitemap.xml")
