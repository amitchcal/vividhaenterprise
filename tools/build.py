#!/usr/bin/env python3
"""Builds every page except the home page, plus the newsletter lists and sitemap.xml.

  python3 tools/build.py            build from saved data
  python3 tools/build.py --fetch    first pull new newsletter issues from the live feed

Page text lives in tools/pages/*.html. Newsletter issues are saved in tools/data/issues.json.
Only the public part of an issue (Introduction and Big Story) is ever saved or published.
Standard library only.
"""
import html, json, re, sys, urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://vividhaenterprise.com"
HUB = "https://vividha-command-centre.vercel.app"
STORE = ROOT / "tools/data/issues.json"
ASSETS = "2"  # raise this number when css/ or js/ files change, so browsers load the new ones
ORG = {"@id": SITE + "/#org"}
esc = lambda s: html.escape(str(s), quote=True)
long_date = lambda d: f"{date.fromisoformat(d).day} {date.fromisoformat(d):%B %Y}"

# ---------- shared page frame ----------

def frame(path, title, desc, body, schema=None, og_type="website", noindex=False, script="", extra_head=""):
    url = SITE + path
    crumbs = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + p} for i, (n, p) in enumerate(schema["crumbs"])]} if schema else None
    ld = ""
    if schema:
        data = json.dumps({"@context": "https://schema.org", "@graph": schema["graph"] + [crumbs]}, ensure_ascii=False).replace("</", "<\\/")
        ld = f'  <script type="application/ld+json">{data}</script>\n'
    robots = '  <meta name="robots" content="noindex" />\n' if noindex else f'  <link rel="canonical" href="{url}" />\n'
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}" />
{robots}  <link rel="icon" type="image/png" href="/img/favicon-64.png" />
  <link rel="apple-touch-icon" href="/img/apple-touch-icon.png" />
  <meta property="og:type" content="{og_type}" />
  <meta property="og:site_name" content="Vividha Enterprise" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:url" content="{url}" />
  <meta property="og:image" content="{SITE}/img/share.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:image:alt" content="Vividha Enterprise: AI training, automation and software" />
  <meta name="twitter:card" content="summary_large_image" />
{extra_head}{ld}  <link rel="stylesheet" href="/css/site.css" />
  <link rel="stylesheet" href="/css/newsletter.css?v={ASSETS}" />
  <link rel="stylesheet" href="/css/pages.css?v={ASSETS}" />
</head>
<body class="pg">
  <header class="nl-page-header">
    <div class="nl-wrap">
      <a href="/" aria-label="Vividha Enterprise home"><img src="/img/logo.png" alt="Vividha Enterprise, the ai shop" width="386" height="148" class="h-12 w-auto" /></a>
      <nav class="pg-nav" aria-label="Main navigation">
        <a href="/about/">About</a>
        <a href="/newsletter/">Newsletter</a>
        <a href="/contact/">Contact</a>
      </nav>
    </div>
  </header>
  <main class="nl-page-main">
{body.strip()}
  </main>
  <footer class="pg-foot">
    <div class="nl-wrap">
      <nav aria-label="Footer navigation">
        <a href="/">Home</a>
        <a href="/about/">About</a>
        <a href="/newsletter/">Newsletter</a>
        <a href="/contact/">Contact</a>
        <a href="/privacy.html">Privacy policy</a>
        <a href="https://accelpro.academy/">AccelPro Academy</a>
        <a href="https://accelsmith.com/">AccelSmith</a>
      </nav>
      <p>Vividha Enterprise Private Limited, 390 S N Roy Road, Kolkata 700038, India</p>
      <p>&copy; {date.today().year} Vividha Enterprise Private Limited. All rights reserved.</p>
    </div>
  </footer>
{script}</body>
</html>
"""

def write(path, text):
    f = ROOT / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")

# ---------- newsletter: read the public part of an issue ----------

class IssueFrame(HTMLParser):
    """Finds the emailed issue (iframe srcdoc) and the 'also in this issue' titles on the archive page."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.doc, self.locked, self.depth, self.grab = "", [], 0, None
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "iframe" and a.get("srcdoc"): self.doc = a["srcdoc"]
        if tag == "div" and (self.depth or "ni-lock" in (a.get("class") or "").split()): self.depth += 1
        if self.depth and tag == "b": self.locked.append({"section": "", "titles": []}); self.grab = "b"
        if self.depth and tag == "li" and self.locked: self.locked[-1]["titles"].append(""); self.grab = "li"
    def handle_endtag(self, tag):
        if tag == "div" and self.depth: self.depth -= 1
        if tag in ("b", "li"): self.grab = None
    def handle_data(self, d):
        if self.grab == "b": self.locked[-1]["section"] += d
        elif self.grab == "li": self.locked[-1]["titles"][-1] += d

class Clean(HTMLParser):
    """Keeps plain text blocks from the email and drops its layout. Stops where the members' part begins."""
    BLOCK, INLINE = {"h2", "h3", "p", "ul", "ol", "li"}, {"strong": "strong", "b": "strong", "em": "em", "i": "em"}
    GATE = "The rest of this issue is for readers"
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.open, self.h2s, self.done = [], [], 0, False
    def handle_starttag(self, tag, attrs):
        if tag == "h2": self.h2s += 1
        if self.h2s > 2: self.done = True  # sections three onwards are for members
        if self.done or not self.h2s: return
        if tag in self.BLOCK: self.open.append(tag); self.out.append(f"<{tag}>")
        elif not any(t in self.BLOCK for t in self.open) and tag != "a": return
        elif tag in self.INLINE: self.open.append(tag); self.out.append(f"<{self.INLINE[tag]}>")
        elif tag == "br": self.out.append("<br>")
        elif tag == "a":
            href = dict(attrs).get("href") or ""
            if re.match(r"https?://", href):
                if not self.open: self.open.append("wrap"); self.out.append("<p>")
                self.open.append("a"); self.out.append(f'<a href="{esc(href)}" target="_blank" rel="noopener">')
    def handle_endtag(self, tag):
        if self.done or tag not in self.open: return
        while self.open:
            t = self.open.pop(); self.out.append(f"</{self.INLINE.get(t, t)}>")
            if t == tag: break
        if self.open == ["wrap"]: self.open.pop(); self.out.append("</p>")
    def handle_data(self, d):
        if self.done or not self.open: return
        if self.GATE in d:
            self.done = True
            while self.out and not re.match(r"</(p|ul|ol|h3)>", self.out[-1]): self.out.pop()  # drop the notice itself
            self.open = []
            return
        self.out.append(html.escape(re.sub(r"\s+", " ", d), quote=False))
    def result(self):
        while self.open:
            t = self.open.pop(); self.out.append("</p>" if t == "wrap" else f"</{self.INLINE.get(t, t)}>")
        s = "".join(self.out)
        s = re.sub(r"<(h2|h3|p|li|strong|em)>\s*</\1>", "", s)
        return re.sub(r"(</(?:h2|h3|p|ul|ol)>)\s*", r"\1\n", s).strip()

def parse_issue(page):
    f = IssueFrame(); f.feed(page)
    c = Clean(); c.feed(f.doc); c.close()
    body = c.result()
    if "<h2>" not in body or len(re.sub(r"<[^>]+>", "", body)) < 400:
        raise ValueError("public part of the issue not found")
    locked = [{"section": s["section"].strip(), "titles": [t.strip() for t in s["titles"]]} for s in f.locked if s["section"].strip()]
    return body, locked

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "vividhaenterprise-site-builder"})
    with urllib.request.urlopen(req, timeout=40) as r: return r.read().decode("utf-8")

def fetch(store):
    ok = True
    for it in json.loads(get(HUB + "/api/newsletter/issues?limit=8"))["issues"]:
        d = it["date"]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d): continue
        try:
            body, locked = parse_issue(get(f"{HUB}/newsletter/{d}"))
            store[d] = {"title": it["title"], "topics": it.get("topics", []), "body": body, "locked": locked}
            print("read issue", d)
        except Exception as e:  # keep the saved copy and carry on with the others
            ok = False; print(f"::warning::Issue {d} was not updated: {e}")
    return ok

# ---------- newsletter pages ----------

def summary(body, limit=155):
    text = html.unescape(re.sub(r"<[^>]+>", "", re.search(r"<p>(.*?)</p>", body, re.S).group(1))).strip()
    if len(text) <= limit: return text
    cut = text[:limit - 1]
    stop = cut.rfind(". ")
    return cut[:stop + 1] if stop >= 70 else cut[:cut.rfind(" ")].rstrip(",;:") + "…"

def card(d, it, h):
    topics = "".join(f"<li>{esc(t)}</li>" for t in it["topics"][:3])
    return (f'<a class="nl-card" href="/newsletter/{d}/" data-date="{d}"><time class="nl-date" datetime="{d}">{long_date(d)}</time>'
            f'<{h} class="nl-title">{esc(it["title"])}</{h}>' + (f'<ul class="nl-topics">{topics}</ul>' if topics else "") + "</a>")

def build_newsletter(store):
    days = sorted(store, reverse=True)
    for i, d in enumerate(days):
        it, path = store[d], f"/newsletter/{d}/"
        full = f"{HUB}/newsletter/{d}?utm_source=website&utm_medium=web&utm_campaign=issue_{d}#join"
        locked = "".join(f"<li><strong>{esc(s['section'])}</strong>" + (": " + esc("; ".join(s["titles"])) if s["titles"] else "") + "</li>" for s in it["locked"])
        newer = f'<a href="/newsletter/{days[i-1]}/">Newer: {long_date(days[i-1])}</a>' if i else ""
        older = f'<a href="/newsletter/{days[i+1]}/">Older: {long_date(days[i+1])}</a>' if i + 1 < len(days) else ""
        title = it["title"] if len(it["title"]) > 38 else f"{it['title']} | AI brief this week"
        body = f"""
    <article>
      <p class="pg-crumb"><a href="/newsletter/">AI brief this week</a></p>
      <h1 class="nl-h pg-h1">{esc(it['title'])}</h1>
      <p class="pg-by">By <a href="/about/">Amit Chakraborty</a>, <time datetime="{d}">{long_date(d)}</time></p>
      <div class="pg-prose">
{it['body']}
      </div>
    </article>
    <section class="pg-box">
      <h2>Also in this issue</h2>
      {f'<ul>{locked}</ul>' if locked else ''}
      <p>The rest of this issue is free to read once you join the newsletter.</p>
      <div class="nl-actions"><a class="nl-btn nl-btn-primary" href="{full}">Read the full issue free</a></div>
    </section>
    <nav class="pg-pager" aria-label="More issues">{newer}{older}<a href="/newsletter/">All issues</a></nav>"""
        desc = summary(it["body"])
        article = {"@type": "Article", "@id": SITE + path + "#article", "headline": it["title"][:110], "description": desc, "datePublished": d,
                   "author": {"@type": "Person", "name": "Amit Chakraborty", "url": SITE + "/about/"}, "publisher": ORG,
                   "image": SITE + "/img/share.png", "mainEntityOfPage": SITE + path, "inLanguage": "en", "isAccessibleForFree": True}
        write(path[1:] + "index.html", frame(path, title, desc, body, og_type="article",
              extra_head=f'  <meta property="article:published_time" content="{d}" />\n',
              schema={"graph": [article], "crumbs": [("Home", "/"), ("Newsletter", "/newsletter/"), (long_date(d), path)]}))

    cards = "\n      ".join(card(d, store[d], "h2") for d in days)
    body = f"""
    <div class="nl-eyebrow">Newsletter</div>
    <h1 class="nl-h">AI brief this week</h1>
    <p class="nl-sub">The AI news that matters for your work, in plain English, every Sunday. Written by Amit Chakraborty for people who use AI at work and do not have time to follow every announcement.</p>
    <div class="nl-actions"><a class="nl-btn nl-btn-primary" data-nl-subscribe href="{HUB}/subscribe" target="_blank" rel="noopener noreferrer">Subscribe free</a></div>
    <div class="nl-grid" data-nl-feed data-limit="50" data-heading="h2">
      {cards}
    </div>"""
    write("newsletter/index.html", frame("/newsletter/", "AI brief this week: weekly AI news | Vividha Enterprise",
          "The AI news that matters for your work, in plain English, every Sunday. Read past issues or subscribe free.", body,
          schema={"graph": [{"@type": "CollectionPage", "name": "AI brief this week", "url": SITE + "/newsletter/", "publisher": ORG,
                  "hasPart": [{"@type": "Article", "headline": store[d]["title"], "url": f"{SITE}/newsletter/{d}/", "datePublished": d} for d in days]}],
                  "crumbs": [("Home", "/"), ("Newsletter", "/newsletter/")]},
          script=f'  <script src="/js/newsletter.js?v={ASSETS}" defer></script>\n'))

    home = (ROOT / "index.html").read_text(encoding="utf-8")
    block = "<!-- issues:start (written by tools/build.py) -->\n        " + "\n        ".join(card(d, store[d], "h3") for d in days[:3]) + "\n        <!-- issues:end -->"
    new, n = re.subn(r"<!-- issues:start.*?<!-- issues:end -->", lambda m: block, home, flags=re.S)
    if n != 1: sys.exit("Home page markers issues:start / issues:end are missing")
    write("index.html", new)

# ---------- other pages ----------

PAGES = {  # file: (path, output, title, description, page type)
    "about.html": ("/about/", "about/index.html", "About Vividha Enterprise and its founders",
        "Vividha Enterprise is a Kolkata company founded by Amit and Aditya Chakraborty. It runs AccelPro Academy, AccelSmith and its own software products.", "AboutPage"),
    "contact.html": ("/contact/", "contact/index.html", "Contact Vividha Enterprise, Kolkata",
        "Contact Vividha Enterprise about AI training, automation work or our software products. Email, WhatsApp, enquiry form and office address in Kolkata.", "ContactPage"),
    "privacy.html": ("/privacy.html", "privacy.html", "Privacy policy | Vividha Enterprise",
        "What the Vividha Enterprise website collects when you send an enquiry, why we use it, who handles it, how long we keep it and the choices you have.", "WebPage"),
}

def build_pages():
    for src, (path, out, title, desc, kind) in PAGES.items():
        body = (ROOT / "tools/pages" / src).read_text(encoding="utf-8")
        name = {"AboutPage": "About", "ContactPage": "Contact"}.get(kind, "Privacy policy")
        script = f'  <script src="/js/contact.js?v={ASSETS}" defer></script>\n' if kind == "ContactPage" else ""
        write(out, frame(path, title, desc, body, script=script,
              schema={"graph": [{"@type": kind, "name": title, "url": SITE + path, "description": desc, "about": ORG}], "crumbs": [("Home", "/"), (name, path)]}))
    write("404.html", frame("/404.html", "Page not found | Vividha Enterprise", "This page does not exist.", (ROOT / "tools/pages/404.html").read_text(encoding="utf-8"), noindex=True))

def build_sitemap(store):
    days = sorted(store, reverse=True)
    urls = [("/", None), ("/about/", None), ("/contact/", None), ("/newsletter/", days[0] if days else None)]
    urls += [(f"/newsletter/{d}/", d) for d in days] + [("/privacy.html", None)]
    rows = "".join(f"<url><loc>{SITE}{p}</loc>" + (f"<lastmod>{m}</lastmod>" if m else "") + "</url>\n" for p, m in urls)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}</urlset>\n')

if __name__ == "__main__":
    store = json.loads(STORE.read_text(encoding="utf-8")) if STORE.exists() else {}
    ok = fetch(store) if "--fetch" in sys.argv else True
    STORE.write_text(json.dumps(dict(sorted(store.items(), reverse=True)), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    build_newsletter(store); build_pages(); build_sitemap(store)
    print(f"built {len(store)} issues and {len(PAGES) + 1} pages")
