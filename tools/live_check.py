#!/usr/bin/env python3
"""Checks the live site's real server answers. Read only: it never submits a form. Standard library only."""
import http.client, json, re, sys
from html.parser import HTMLParser
from urllib.parse import urlparse

H = "vividhaenterprise.com"; S = f"https://{H}"
UA = "Mozilla/5.0 (compatible; vividhaenterprise-site-check)"
out, bad = [], 0

def get(url, ua=UA):
    u = urlparse(url)
    c = (http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection)(u.netloc, timeout=40)
    c.request("GET", (u.path or "/") + (f"?{u.query}" if u.query else ""), headers={"User-Agent": ua, "Accept": "text/html,*/*"})
    r = c.getresponse()
    return r.status, {k.lower(): v for k, v in r.getheaders()}, r.read().decode("utf-8", "replace")

def report(ok, item, detail=""):
    global bad
    bad += not ok
    out.append(f"{'PASS' if ok else 'FAIL'} | {item} | {detail}")

class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(); self.meta, self.links, self.heads, self.ld, self.canon, self.title = {}, [], [], [], "", ""
        self._t = self._ld = False; self.feed(text)
    def handle_starttag(self, t, a):
        a = dict(a)
        if t == "meta": self.meta[a.get("name") or a.get("property") or ""] = a.get("content", "")
        if t == "a" and a.get("href"): self.links.append(a["href"])
        if re.fullmatch("h[1-6]", t): self.heads.append(int(t[1]))
        if t == "link" and a.get("rel") == "canonical": self.canon = a["href"]
        self._t = self._t or (t == "title" and not self.title)
        if t == "script" and a.get("type") == "application/ld+json": self._ld = True; self.ld.append("")
    def handle_endtag(self, t):
        if t == "title": self._t = False
        if t == "script": self._ld = False
    def handle_data(self, d):
        if self._t: self.title += d
        if self._ld: self.ld[-1] += d

for src, to in [(f"https://www.{H}/", S + "/"), (S + "/index.html", S + "/"), (f"https://www.{H}/about/", S + "/about/"),
                (S + "/newsletters.html", S + "/newsletter/"), (f"http://{H}/", S + "/"), (f"http://{H}/about/", S + "/about/")]:
    st, h, _ = get(src); report(st in (301, 308) and h.get("location") == to, src, f"{st} -> {h.get('location', '-')}")
st, h, _ = get(f"http://www.{H}/"); report(st in (301, 308), f"http://www.{H}/", f"{st} -> {h.get('location', '-')}")
st, h, t = get(S + "/no-such-page-check"); report(st == 404 and "This page does not exist" in t, "wrong address", f"{st}, own 404 page: {'This page does not exist' in t}")
st, h, robots = get(S + "/robots.txt"); report(st == 200 and "sitemap.xml" in robots, "robots.txt", str(st))
st, h, sm = get(S + "/sitemap.xml"); urls = re.findall(r"<loc>(.*?)</loc>", sm); report(st == 200 and len(urls) > 6, "sitemap.xml", f"{st}, {len(urls)} pages")

internal = set()
for u in urls:
    st, h, t = get(u); p = Page(t); d = p.meta.get("description", "")
    og = [k for k in ("og:title", "og:description", "og:image", "og:url", "og:type", "twitter:card") if not p.meta.get(k)]
    noidx = "noindex" in p.meta.get("robots", "") + h.get("x-robots-tag", "")
    try: [json.loads(x) for x in p.ld]; ld = len(p.ld)
    except ValueError: ld = 0
    skip = any(b - a > 1 for a, b in zip(p.heads, p.heads[1:]))
    ok = st == 200 and p.canon == u and p.heads.count(1) == 1 and not og and not noidx and ld and not skip and 70 <= len(d) <= 160 and len(p.title) <= 65
    report(ok, u.replace(S, ""), f"{st}, title {len(p.title)}, description {len(d)}, h1 {p.heads.count(1)}, missing tags {og or 'none'}, noindex {noidx}, data blocks {ld}")
    internal |= {l.split("#")[0] for l in p.links if l.startswith("/") and l.split("#")[0]}
    if u == S + "/":
        report("claude:search" not in t and "draft for owner" not in t.lower(), "VE-01 draft note absent")
        report(p.title == "Vividha Enterprise | AI Training, Automation and Software", "VE-04 title", p.title)
        report(len(re.findall(r'<h3><button type="button"[^>]*faq-trigger', t)) == 7, "VE-05 seven FAQ h3 headings")
        report("based in Kolkata" in t, "ALL-06 based in Kolkata")
        report("<script src=\"js/three" not in t, "VE-09 3D script not in the page code")
        report("affiqube.com" not in t, "no affiqube.com link")
    if u.endswith("/newsletter/"): report(t.count('class="nl-card" href="/newsletter/2') >= 2, "VE-03 issue links in the HTML", str(t.count('class="nl-card" href="/newsletter/2')))
broken = [f"{l} {get(S + l)[0]}" for l in sorted(internal) if get(S + l)[0] != 200]
report(not broken, "internal links", f"{len(internal)} checked, broken: {broken or 'none'}")
st, h, _ = get(S + "/img/share.png"); report(st == 200 and h.get("content-type") == "image/png", "share image", f"{st} {h.get('content-type')}")
st, h, _ = get(S + "/", "Mozilla/5.0 (compatible; GPTBot/1.2; +https://openai.com/gptbot)"); out.append(f"INFO | ALL-08 GPTBot request | {st}")
out.append(f"INFO | ALL-11 Strict-Transport-Security | {get(S + '/')[1].get('strict-transport-security', 'not set')}")
print("\n".join(out))
print("::notice title=Live check::" + f"{bad} failed%0A" + "%0A".join(x.replace("%", "%25") for x in out))
sys.exit(1 if bad else 0)
