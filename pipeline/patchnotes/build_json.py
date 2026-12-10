#!/usr/bin/env python3
"""Turns the Markdown wiki (build_md.py) into patchnotes.json for Datacube's #/patchnotes pages.

Links are rewritten to Datacube routes: #/patchnotes/p/<date>, #/patchnotes/t/<topic>,
#/patchnotes/stichwoerter, #/patchnotes/themen, #/patchnotes (start)."""
import json, os, re, subprocess, sys, html, urllib.parse

WIKI, OUT = sys.argv[1], sys.argv[2]
INDEX = sys.argv[3] if len(sys.argv) > 3 else None   # index.json from fetch.py: marks patches without notes

def md2html(md):
    return subprocess.run(["pandoc", "-f", "gfm", "-t", "html", "--wrap=none"], input=md,
                          capture_output=True, text=True, check=True).stdout

def fix_links(h):
    def r(m):
        href = m.group(1)
        if href.startswith("wiki:"):
            return f'href="#/w/{href[5:]}"'
        if href.startswith("http"):
            return f'href="{href}" target="_blank" rel="noopener"'
        base = href.split("/")[-1]
        name = base[:-3] if base.endswith(".md") else base
        if "themen/" in href and name == "README":
            return 'href="#/patchnotes/themen"'
        if name == "README":
            return 'href="#/patchnotes"'
        if name == "stichwoerter":
            return 'href="#/patchnotes/stichwoerter"'
        if "themen/" in href or (href.startswith(name) and False):
            return f'href="#/patchnotes/t/{name}"'
        if "patches/" in href or re.match(r"\d{4}-\d\d-\d\d", name):
            return f'href="#/patchnotes/p/{name}"'
        return f'href="#/patchnotes/t/{name}"'
    return re.sub(r'href="([^"]+)"', r, h)

ALLOWED = {"p", "ul", "ol", "li", "a", "strong", "em", "del", "h2", "h3", "h4", "h5", "h6", "table", "thead", "tbody",
           "tr", "td", "th", "hr", "br", "code", "blockquote"}

def sanitize(h):
    """keep only plain formatting tags; drop every attribute except href on links (and no javascript: links)"""
    def tag(m):
        close, name, attrs = m.group(1), m.group(2).lower(), m.group(3)
        if name not in ALLOWED:
            return ""
        if close:
            return f"</{name}>"
        if name == "a":
            hm = re.search(r'href="([^"]*)"', attrs)
            href = hm.group(1) if hm else ""
            if not re.match(r"(https?://|#/)", href):
                return "<a>"
            ext = ' target="_blank" rel="noopener"' if href.startswith("http") else ""
            return f'<a href="{href}"{ext}>'
        return f"<{name}>"
    h = re.sub(r"<(script|style|iframe)\b.*?</\1>", "", h, flags=re.S | re.I)
    return re.sub(r"<(/?)([a-zA-Z0-9]+)([^>]*)>", tag, h)

def datacube_links(h):
    """keyword index: next to the Fandom link of a term, link Datacube's own search for it"""
    def r(m):
        term = html.unescape(m.group(1))
        return m.group(0) + f' · <a href="#/search?q={urllib.parse.quote(term)}">Datacube</a>'
    return re.sub(r'<strong>([^<]+)</strong> \(<a href="[^"]+"[^>]*>Fandom</a>', r, h)

def text_of(h):
    t = re.sub(r"<[^>]+>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()

pages = []
# Patches
for f in sorted(os.listdir(f"{WIKI}/patches")):
    md = open(f"{WIKI}/patches/{f}").read()
    fm = dict(re.findall(r'^(\w+): "?(.*?)"?$', md.split("---")[1], re.M))
    body = md.split("---", 2)[2]
    body = re.sub(r"^← .*\n|^\[Übersicht\].*\n", "", body, flags=re.M)   # Navigationszeilen
    body = re.sub(r"^# .*\n", "", body, count=1, flags=re.M)
    h = fix_links(md2html(body))
    pages.append(dict(id=f[:-3], k="p", t=fm.get("titel"), n=fm.get("name", ""), d=fm.get("datum", ""),
                      b=fm.get("build", ""), a=fm.get("api", ""), h=h))
# Themen
groups = []
tr = open(f"{WIKI}/themen/README.md").read()
for g in re.split(r"^## ", tr, flags=re.M)[1:]:
    name, rest = g.split("\n", 1)
    items = re.findall(r"- \[(.*?)\]\((.*?)\.md\) \((\d+)\)", rest)
    groups.append(dict(g=name.strip(), i=[dict(t=t, id=s, c=int(c)) for t, s, c in items]))
for f in sorted(os.listdir(f"{WIKI}/themen")):
    if f == "README.md": continue
    md = open(f"{WIKI}/themen/{f}").read()
    title = re.match(r"# (.*)", md).group(1)
    body = re.sub(r"^# .*\n", "", md, count=1, flags=re.M)
    body = re.sub(r"^Alle Patchnotes-Abschnitte.*\n", "", body, flags=re.M)
    pages.append(dict(id=f[:-3], k="t", t=title, h=fix_links(md2html(body))))
# Stichwörter
md = open(f"{WIKI}/stichwoerter.md").read()
md = re.sub(r"^# .*\n", "", md, count=1, flags=re.M)
md = "\n".join(l for l in md.split("\n") if "](#a)" not in l)
md = md.replace("Zurück zur [Startseite](README.md).", "")
pages.append(dict(id="stichwoerter", k="s", t="Stichwortverzeichnis", h=datacube_links(fix_links(md2html(md)))))

for p in pages:
    p["h"] = sanitize(p["h"])
# patches listed on the overview page that have no page of their own on Fandom
MON = dict(Jan=1, Feb=2, Mar=3, Apr=4, May=5, Jun=6, Jul=7, Aug=8, Sep=9, Oct=10, Nov=11, Dec=12)
if INDEX:
    have = {p["id"] for p in pages if p["k"] == "p"}
    for row in json.load(open(INDEX)).split("\n|-")[1:]:
        cells = [c.strip() for c in re.findall(r"^\|\s?(.*)$", row, re.M)]
        if len(cells) < 5 or not cells[0].startswith("[[Patch"):
            continue
        m = re.match(r"(\d+) (\w{3})\w* (\d{4})", cells[1])
        if not m:
            continue
        d = f"{m[3]}-{MON[m[2]]:02d}-{int(m[1]):02d}"
        if d in have:
            continue
        have.add(d)
        pages.append(dict(id=d, k="m", t=cells[0].strip("[]"), n=cells[2], d=d, b=cells[3], a=cells[4], h=""))

lic = re.search(r"## Lizenz und Quelle\n\n(.*)", open(f"{WIKI}/README.md").read(), re.S).group(1).strip()
# one page per line, so git and GitHub can diff the file
doc = dict(groups=groups, lic=sanitize(fix_links(md2html(lic))))
with open(OUT, "w") as f:
    f.write(json.dumps(doc, ensure_ascii=False, separators=(",", ":"))[:-1] + ',"pages":[\n')
    f.write(",\n".join(json.dumps(p, ensure_ascii=False, separators=(",", ":")) for p in pages))
    f.write("\n]}\n")
print(len(pages), os.path.getsize(OUT))
