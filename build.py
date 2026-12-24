#!/usr/bin/env python3
"""Builds the website into _site/: one page per language. Needs only Python 3.

    python3 build.py            build
    python3 build.py --serve    build, show it on http://localhost:8000 and reload on changes
"""
import base64
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
import threading
import time
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
CONFIG = json.loads((ROOT / "src/config.json").read_text("utf-8"))
LANGS = CONFIG["languages"]  # code -> name, the first one is the start page
DEFAULT = next(iter(LANGS))
URL = CONFIG["url"].rstrip("/")

# The legal pages exist in English and German, other languages link to English.
LANGS_LEGAL = ("en", "de")
LEGAL = {"imprint": {"en": "/imprint/", "de": "/de/impressum/"},
         "privacy_policy": {"en": "/privacy/", "de": "/de/datenschutz/"}}


def esc(text):
    return html.escape(text, quote=True)


def asset(url):
    """Adds a fingerprint, so browsers never combine a new page with an old, cached file."""
    return f"{url}?v={hashlib.sha256((ROOT / 'static' / url[1:]).read_bytes()).hexdigest()[:10]}"


def stamp_media(page):
    """Fingerprints every picture and video in the page: a replaced clip keeps its name, but not its address."""
    return re.sub(r'(?<=")/(?:img|video)/[^"?]+(?=")', lambda m: asset(m[0]), page)


def path(lang):
    return "/" if lang == DEFAULT else f"/{lang}/"


def languages(lang):
    return "".join(
        f'<a href="{path(l)}" lang="{l}" hreflang="{l}" aria-label="{name}"'
        f'{" aria-current=\"page\"" if l == lang else ""}>{l.upper()}</a>'
        for l, name in LANGS.items())


def legal_links(texts, lang):
    page = lang if lang in LANGS_LEGAL else "en"
    links = "<br>".join(f'<a href="{urls[page]}" hreflang="{page}">{esc(texts[key])}</a>' for key, urls in LEGAL.items())
    return f'<p style="margin: 0">{links}</p>'


def legal_page(key, lang, texts):
    text = (ROOT / f"src/legal/{key}.{lang}.html").read_text("utf-8")
    # Spam bots read the page source, so the address is only in there scrambled. mail.js puts it back together.
    address = CONFIG["email"].replace(" (at) ", "@")
    text = text.replace("{{@email}}", base64.b64encode(address[::-1].encode()).decode())
    text = text.replace("{{@email_text}}", esc(CONFIG["email"]))
    other = "".join(f'<a href="{url}" lang="{l}" hreflang="{l}" aria-label="{LANGS[l]}"'
                    f'{" aria-current=\"page\"" if l == lang else ""}>{l.upper()}</a>' for l, url in LEGAL[key].items())
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(texts[key])} | Gothic Unity</title>
<meta name="theme-color" content="#121011">
<link rel="icon" type="image/png" href="/img/logo.png">
<link rel="stylesheet" href="{asset("/css/site.css")}">
</head>
<body>
<div class="skin legal-page">
<nav class="bar"><a class="home" href="{path(lang)}"><img src="/img/logo.png" alt="">Gothic Unity</a>
<div class="menu" data-open="true"><div class="langs" role="group" aria-label="{esc(texts["language"])}">{other}</div></div>
<span class="ledge" aria-hidden="true"></span></nav>
<main class="legal">
{text}</main>
</div>
<script src="{asset("/js/mail.js")}"></script>
</body>
</html>
"""


def release_buttons(chronicle):
    return "".join(
        f'<button type="button" data-release="{r["id"]}" aria-pressed="{"false" if n else "true"}">{r["id"]}</button>'
        for n, r in enumerate(chronicle))


def releases(chronicle, lang, texts):
    """Phones first show three points of a release (class "rest" hides the others)."""
    out = []
    for n, release in enumerate(chronicle):
        groups, rest = [], False
        for g, group in enumerate(release["groups"]):
            items = []
            for i, entry in enumerate(group["entries"]):
                hide = g > 0 or i > 2
                rest |= hide
                items.append(f'<li{" class=\"rest\"" if hide else ""}>{esc(entry[lang])}</li>')
            groups.append(f'<div class="group{" rest" if g else ""}"><h5>{esc(group["title"][lang])}</h5>'
                          f'<ul>{"".join(items)}</ul></div>')
        more = (f'<button type="button" class="btn all" aria-expanded="false">'
                f'<span>{esc(texts["show_more"])}</span><span>{esc(texts["show_less"])}</span></button>') if rest else ""
        out.append(f'<div class="page" data-fold="" data-release="{release["id"]}"{" hidden" if n else ""}>\n'
                   f'<h4>{esc(release["title"][lang])}</h4>\n<p class="date">{esc(release["date"][lang])}</p>\n'
                   f'<div class="groups">{"".join(groups)}</div>\n{more}\n</div>')
    return "\n".join(out)


def head(lang, texts):
    alternates = "\n".join(f'<link rel="alternate" hreflang="{l}" href="{URL}{path(l)}">' for l in LANGS)
    # The start page sends visitors to their language, unless they picked one before.
    redirect = "" if lang != DEFAULT else """<script>
(() => {
  let saved = null;
  try { saved = localStorage.getItem('lang'); } catch { /* storage is blocked */ }
  const known = %s;
  const wish = [saved, ...(navigator.languages || [])].filter(Boolean).map((l) => l.slice(0, 2).toLowerCase());
  const lang = wish.find((l) => known.includes(l));
  if (lang && lang !== '%s') location.replace('/' + lang + '/' + location.hash);
})();
</script>
""" % (json.dumps(list(LANGS)), DEFAULT)
    title, text = esc(texts["page_title"]), esc(texts[CONFIG["description_text"]])
    return f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
{redirect}<meta name="description" content="{text}">
<link rel="canonical" href="{URL}{path(lang)}">
{alternates}
<link rel="alternate" hreflang="x-default" href="{URL}/">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{text}">
<meta property="og:url" content="{URL}{path(lang)}">
<meta property="og:image" content="{URL}{CONFIG["share_image"]}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#121011">
<link rel="icon" type="image/png" href="/img/logo.png">
<link rel="stylesheet" href="{asset("/css/site.css")}">"""


def fill(template, lang, texts, blocks):
    def value(match):
        space, key = match[1], match[2]
        if key.startswith("@"):
            return space + blocks[key[1:]]
        text = texts[key]
        # ", what you want" follows a link directly, without a space
        return ("" if text[:1] in (",", ".") else space) + esc(text)
    return re.sub(r"( ?)\{\{(@?\w+)\}\}", value, template)


class Balance(HTMLParser):
    """Stops the build when a tag in the template is not closed or closed twice."""
    VOID = {"img", "br", "link", "meta", "input"}

    def __init__(self):
        super().__init__()
        self.open = []

    def handle_starttag(self, tag, attrs):
        if tag not in self.VOID:
            self.open.append((tag, self.getpos()[0]))

    def handle_endtag(self, tag):
        if not self.open or self.open[-1][0] != tag:
            sys.exit(f"Page line {self.getpos()[0]}: </{tag}> does not fit, open is {self.open[-1:]}")
        self.open.pop()


def build(preview=False):
    """The preview only warns about empty texts, so it keeps working while somebody writes them."""
    template = (ROOT / "src/template.html").read_text("utf-8")
    chronicle = json.loads((ROOT / "src/chronicle.json").read_text("utf-8"))
    texts = {l: json.loads((ROOT / f"src/i18n/{l}.json").read_text("utf-8")) for l in LANGS}
    for lang in LANGS:
        missing, extra = texts[DEFAULT].keys() - texts[lang].keys(), texts[lang].keys() - texts[DEFAULT].keys()
        empty = [k for k, v in texts[lang].items() if not v.strip()]
        if preview and empty:
            print(f"Warning: src/i18n/{lang}.json has empty texts, the website cannot be published like this: {empty}")
        if missing or extra or empty and not preview:
            sys.exit(f"src/i18n/{lang}.json: missing {sorted(missing)}, unknown {sorted(extra)}, empty {empty}")
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "static", OUT)
    for lang in LANGS:
        body = fill(template, lang, texts[lang], {
            "languages": languages(lang), "legal_links": legal_links(texts[lang], lang),
            "release_buttons": release_buttons(chronicle), "releases": releases(chronicle, lang, texts[lang])})
        body = stamp_media(body)
        check = Balance()
        check.feed(body)
        if check.open:
            sys.exit(f"Not closed: {check.open}")
        page = OUT / path(lang).strip("/") / "index.html"
        page.parent.mkdir(exist_ok=True)
        page.write_text(f'<!doctype html>\n<html lang="{lang}">\n<head>\n{head(lang, texts[lang])}\n</head>\n<body>\n'
                        f'{body}<script src="{asset("/js/site.js")}"></script>\n</body>\n</html>\n', "utf-8")
    for key, urls in LEGAL.items():
        for lang, url in urls.items():
            page = OUT / url.strip("/") / "index.html"
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text(legal_page(key, lang, texts[lang]), "utf-8")
    pages = "".join(f"<url><loc>{URL}{path(l)}</loc></url>" for l in LANGS)
    (OUT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{pages}</urlset>\n')
    print(f"Built {len(LANGS)} pages in {OUT}")


def stamps():
    """When was which source file last changed?"""
    found = {}
    for file in [ROOT / "build.py", *(ROOT / "src").rglob("*"), *(ROOT / "static").rglob("*")]:
        try:
            found[file] = file.stat().st_mtime_ns
        except FileNotFoundError:
            pass  # editors create and delete temporary files while saving
    return found


def serve(seen, port=8000):
    """Shows the website. After a change it builds again and open pages reload themselves."""
    version = str(time.time_ns())

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args):
            super().__init__(*args, directory=OUT)

        def do_GET(self):
            url = self.path.partition("?")[0]
            page = Path(self.translate_path(url)) / "index.html"
            if url == "/__version":
                self.reply(version.encode(), "text/plain")
            elif url.endswith("/") and page.is_file():
                # Only added here, the published pages in _site/ never contain it.
                script = """<script>
setInterval(async () => {
  try {
    const now = await (await fetch('/__version')).text();
    if (now !== '%s') location.reload();
  } catch { /* the server is stopped, reload once it is back */ }
}, 500);
</script>
""" % version
                self.reply(page.read_bytes() + script.encode(), "text/html; charset=utf-8")
            else:
                super().do_GET()

        def reply(self, body, kind):
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_request(self, *args):
            if self.path != "/__version":
                super().log_request(*args)

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"http://localhost:{port} (reloads on changes, Ctrl+C stops)")
    try:
        while True:
            time.sleep(0.3)
            now = stamps()
            if now != seen:
                seen = now
                # A new process also picks up changes in build.py and config.json, and a mistake does not stop the server.
                if subprocess.run([sys.executable, ROOT / "build.py", "--preview"]).returncode == 0:
                    version = str(time.time_ns())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    before = stamps()
    build(preview="--serve" in sys.argv or "--preview" in sys.argv)
    if "--serve" in sys.argv:
        serve(before)
