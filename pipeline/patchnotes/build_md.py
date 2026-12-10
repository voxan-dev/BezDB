#!/usr/bin/env python3
"""Builds a Markdown wiki from pages.json (Fandom wikitext): one page per patch, topic pages, keyword index.
Usage: build_md.py pages.json outdir [--keep-wikilinks]"""
import json, re, subprocess, sys, os, collections, datetime, shutil, urllib.parse

SRC = sys.argv[1]
OUT = sys.argv[2]
KEEP_WIKI = "--keep-wikilinks" in sys.argv[3:]
pages = json.load(open(SRC))
BASE = "https://wildstar.fandom.com/wiki/"

def furl(title):
    return BASE + urllib.parse.quote(title.replace(" ", "_"), safe="/:'(),!")

def pdate(title):
    m = re.match(r"Patch (\d+)/(\d+)/(\d{4})", title)
    if m:
        return datetime.date(int(m[3]), int(m[1]), int(m[2]))
    return None

def strip_links(s):
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[https?://\S+ ([^\]]*)\]", r"\1", s)
    s = re.sub(r"'''?", "", s)
    return s.strip()

def parse_infobox(w):
    m = re.match(r"\s*\{\{patch infobox(.*?)\n\}\}", w, re.S | re.I)
    info = {}
    if not m:
        return info, w
    for line in m.group(1).split("\n|"):
        if "=" in line:
            k, v = line.split("=", 1)
            info[k.strip(" |\n")] = v.strip()
    return info, w[m.end():]

def ext_links(s):
    return [(u, t) for u, t in re.findall(r"\[(https?://\S+) ([^\]]*)\]", s)]

# ---------- Synonyme für Themen ----------
SYN = {
    "PVP": "PvP", "UI": "User Interface", "Décor": "Decor", "Holo-Wardrobe": "Holo Wardrobe",
    "Class": "Classes", "Characters": "Character", "Video": "Videos", "Itemization": "Items",
    "AMPs General": "AMPs", "LUA API": "Addons", "Apollo API": "Addons",
}
def norm(h):
    h = strip_links(h).strip(" :")
    return SYN.get(h, h)

def slug(s):
    s = s.lower().replace("'", "").replace("&", "und")
    s = re.sub(r"[^a-z0-9äöüß]+", "-", s).strip("-")
    return s

# ---------- Patch-Liste ----------
plist = []
for title, p in pages.items():
    info, body = parse_infobox(p["wikitext"])
    d = pdate(title) or pdate(info.get("patchnum", ""))
    plist.append(dict(title=title, info=info, body=body, date=d, **{k: p[k] for k in ("revid", "timestamp")}))
plist.sort(key=lambda x: (x["date"] or datetime.date(1, 1, 1)))
for p in plist:
    p["file"] = p["date"].isoformat() if p["date"] else slug(p["title"])
    p["name"] = strip_links(p["info"].get("name", "")) or ""
    p["label"] = p["date"].isoformat() + (f" · {p['name']}" if p["name"] else "")
bytitle = {p["title"]: p for p in plist}

# ---------- Abschnitte sammeln (für Themen) ----------
def sections(body):
    """liefert Liste (pfad, ebene, rohtext) – nur direkter Text bis zur nächsten Überschrift gleicher/höherer Ebene"""
    hs = [(m.start(), m.end(), len(m.group(1)), m.group(2)) for m in re.finditer(r"^(=+)\s*(.*?)\s*\1\s*$", body, re.M)]
    res = []
    stack = []
    for i, (s, e, lvl, txt) in enumerate(hs):
        while stack and stack[-1][0] >= lvl:
            stack.pop()
        stack.append((lvl, norm(txt)))
        end = len(body)
        for s2, e2, l2, t2 in hs[i + 1:]:
            if l2 <= lvl:
                end = s2
                break
        res.append(([t for _, t in stack], lvl, body[e:end]))
    return res

topic_hits = collections.defaultdict(list)   # topic -> [(patch, path, lvl, raw)]
parent_count = collections.defaultdict(collections.Counter)
for p in plist:
    for path, lvl, raw in sections(p["body"]):
        t = path[-1]
        if t in ("Highlights", "General", "Videos", "Cinematics", "Art", "Audio"):
            continue
        if not raw.strip():
            continue
        topic_hits[t].append((p, path, lvl, raw))
        parent_count[t][path[0] if len(path) > 1 else "(Hauptabschnitt)"] += 1
topics = {t: hits for t, hits in topic_hits.items() if len({h[0]["title"] for h in hits}) >= 2}
topic_slug = {t: slug(t) for t in topics}

GROUP = {
    "Classes": "Klassen", "Paths": "Pfade", "Raids": "Raids", "Dungeons": "Dungeons",
    "PvP": "PvP", "Content": "Inhalte & Zonen", "Adventures": "Abenteuer", "Expeditions": "Expeditionen",
    "Housing": "Housing", "Economy": "Wirtschaft", "Character": "Charakter & Items",
    "User Interface": "Benutzeroberfläche", "Items": "Charakter & Items",
}
def group_of(t):
    if t in GROUP and parent_count[t].get("(Hauptabschnitt)", 0):
        return "Hauptbereiche"
    par = parent_count[t].most_common(1)[0][0]
    return GROUP.get(par, "Hauptbereiche" if par == "(Hauptabschnitt)" else "Sonstiges")

# ---------- Wikitext -> Markdown ----------
link_targets = collections.defaultdict(lambda: collections.defaultdict(set))  # target -> patch -> sections

def pre(w):
    w = re.sub(r"\{\{(tocright|stub)\}\}", "", w, flags=re.I)
    w = w.replace("{{*}}", "•")
    w = re.sub(r"\{\{ilink\|([^}|]*)[^}]*\}\}", r"[[\1]]", w)
    w = re.sub(r"\{\{#ev:youtube\|([^|}]*)[^}]*\}\}", r"[https://www.youtube.com/watch?v=\1 Video (YouTube)]", w)
    w = re.sub(r"\[\[(File|Image|Datei):[^\]]*\]\]", "", w, flags=re.I)
    w = re.sub(r"\[\[Category:[^\]]*\]\]", "", w, flags=re.I)
    return w

def to_md(w, depth):
    """depth: relative Pfadtiefe für Links ('' oder '../')"""
    md = subprocess.run(["pandoc", "-f", "mediawiki", "-t", "gfm", "--wrap=none"], input=pre(w),
                        capture_output=True, text=True, check=True).stdout
    def repl(m):
        text, target = m.group(1), m.group(2)
        tgt = urllib.parse.unquote(target).replace("_", " ")
        tt = norm(tgt)
        if tt in topic_slug:
            return f"[{text}]({depth}themen/{topic_slug[tt]}.md)"
        if tgt in bytitle:
            return f"[{text}]({depth}patches/{bytitle[tgt]['file']}.md)"
        if KEEP_WIKI:   # for Datacube: keep the wiki target, the page links it to its own entry if it has one
            return f"[{text}](wiki:{urllib.parse.quote(tgt)})"
        return text
    md = re.sub(r"\[((?:[^\[\]]|\[[^\]]*\])*)\]\((\S+?) \"wikilink\"\)", repl, md)
    md = md.replace("\\<", "<").replace("\\>", ">").replace("\\[", "[").replace("\\]", "]")
    return md.strip() + "\n"

LIC = ("Quelle: [{t}]({u}) im WildStar-Wiki auf Fandom (Revision {r}, Stand {ts}). "
       "Inhalt lizenziert unter [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/), "
       "Autoren siehe [Versionsgeschichte]({u}?action=history). Für dieses Wiki nach Markdown umgewandelt.")

if os.path.exists(OUT):
    shutil.rmtree(OUT)
os.makedirs(f"{OUT}/patches"); os.makedirs(f"{OUT}/themen")

# ---------- Patch-Seiten ----------
for i, p in enumerate(plist):
    info = p["info"]
    # Wikilinks einsammeln
    for path, lvl, raw in [([], 0, p["body"].split("\n==", 1)[0])] + sections(p["body"]):
        for t in re.findall(r"\[\[([^|\]#]+)", raw if lvl else raw):
            t = t.strip()
            if t and not t.lower().startswith(("file:", "image:", "category:")):
                link_targets[t][p["file"]].add(path[-1] if path else "Einleitung")
    fm = ["---", f'titel: "{p["title"]}"']
    if p["name"]: fm.append(f'name: "{p["name"]}"')
    if p["date"]: fm.append(f"datum: {p['date'].isoformat()}")
    if info.get("build"): fm.append(f'build: "{strip_links(info["build"])}"')
    if info.get("api"): fm.append(f'api: "{strip_links(info["api"])}"')
    fm += [f"quelle: {furl(p['title'])}", f"revision: {p['revid']}", "lizenz: CC BY-SA 3.0", "---", ""]
    head = f"# {p['title']}" + (f" – {p['name']}" if p["name"] else "") + "\n\n"
    rows = []
    if p["date"]: rows.append(("Datum", p["date"].strftime("%d.%m.%Y")))
    if info.get("build"): rows.append(("Build", strip_links(info["build"])))
    if info.get("api"): rows.append(("API-Version", strip_links(info["api"])))
    el = ext_links(info.get("links", ""))
    if el: rows.append(("Original", ", ".join(f"[{t}]({u})" for u, t in el)))
    nav = []
    if i > 0: nav.append(f"← [{plist[i-1]['label']}]({plist[i-1]['file']}.md)")
    nav.append("[Übersicht](../README.md)")
    if i < len(plist) - 1: nav.append(f"[{plist[i+1]['label']}]({plist[i+1]['file']}.md) →")
    tbl = "| | |\n|---|---|\n" + "".join(f"| {a} | {b} |\n" for a, b in rows) if rows else ""
    body = to_md(p["body"], "../")
    txt = "\n".join(fm) + head + tbl + "\n" + " · ".join(nav) + "\n\n" + body + "\n---\n\n" + \
          " · ".join(nav) + "\n\n" + LIC.format(t=p["title"], u=furl(p["title"]), r=p["revid"], ts=p["timestamp"][:10]) + "\n"
    open(f"{OUT}/patches/{p['file']}.md", "w").write(txt)

# ---------- Themen-Seiten ----------
groups = collections.defaultdict(list)
for t, hits in topics.items():
    g = group_of(t)
    groups[g].append(t)
    out = [f"# {t}\n", f"Alle Patchnotes-Abschnitte zu **{t}**, chronologisch. "
           f"Zurück zur [Themenübersicht](README.md) oder zur [Startseite](../README.md).\n"]
    seen = set()
    for p, path, lvl, raw in hits:
        key = (p["title"], tuple(path))
        if key in seen: continue
        seen.add(key)
        # Unterabschnitte eine Ebene tiefer, damit Hierarchie erhalten bleibt
        shifted = re.sub(r"^(=+)(.*?)\1\s*$", lambda m: "=" * min(len(m.group(1)) - lvl + 3, 6) + m.group(2) + "=" * min(len(m.group(1)) - lvl + 3, 6), raw, flags=re.M)
        crumbs = " › ".join(path)
        out.append(f"\n## {p['label']}\n\n*[{p['title']}](../patches/{p['file']}.md) › {crumbs}*\n\n" + to_md(shifted, "../"))
    out.append("\n---\n\nZusammengestellt aus den Patchnotes im [WildStar-Wiki auf Fandom](https://wildstar.fandom.com/wiki/Patch_notes), "
               "lizenziert unter [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Quellenangabe je Patch auf der jeweiligen Patch-Seite.\n")
    open(f"{OUT}/themen/{topic_slug[t]}.md", "w").write("".join(out))

ORDER = ["Hauptbereiche", "Klassen", "Pfade", "Dungeons", "Raids", "Abenteuer", "Expeditionen", "PvP",
         "Inhalte & Zonen", "Charakter & Items", "Wirtschaft", "Housing", "Benutzeroberfläche", "Sonstiges"]
tl = ["# Themen\n", "Jede Themenseite sammelt alle Abschnitte mit dieser Überschrift aus allen Patches, älteste zuerst. "
      "Die Zahl nennt, in wie vielen Patches das Thema vorkommt.\n"]
for g in ORDER + sorted(set(groups) - set(ORDER)):
    if g not in groups: continue
    tl.append(f"\n## {g}\n\n")
    for t in sorted(groups[g], key=lambda x: (-len({h[0]['title'] for h in topics[x]}), x)):
        n = len({h[0]["title"] for h in topics[t]})
        tl.append(f"- [{t}]({topic_slug[t]}.md) ({n})\n")
open(f"{OUT}/themen/README.md", "w").write("".join(tl))

# ---------- Stichwortverzeichnis ----------
sw = ["# Stichwortverzeichnis\n", "Alle Begriffe, die in den Patchnotes auf eine Wiki-Seite verlinkt sind (Fähigkeiten, Items, "
      "Gegner, Zonen …), mit den Patches und Abschnitten, in denen sie vorkommen. Zurück zur [Startseite](README.md).\n"]
letters = collections.defaultdict(list)
for t in sorted(link_targets, key=lambda s: s.lower()):
    if t in bytitle: continue
    ch = t[0].upper() if t[0].isalpha() else "#"
    letters[ch].append(t)
sw.append("\n" + " · ".join(f"[{c}](#{c.lower() if c != '#' else 'zahlen'})" for c in sorted(letters)) + "\n")
for c in sorted(letters):
    sw.append(f"\n## {c if c != '#' else 'Zahlen'}\n\n")
    for t in letters[c]:
        refs = []
        for f in sorted(link_targets[t]):
            secs = ", ".join(sorted(link_targets[t][f]))
            refs.append(f"[{f}](patches/{f}.md) ({secs})")
        own = f" · Thema: [{norm(t)}](themen/{topic_slug[norm(t)]}.md)" if norm(t) in topic_slug else ""
        sw.append(f"- **{t}** ([Fandom]({furl(t)})){own}: " + "; ".join(refs) + "\n")
open(f"{OUT}/stichwoerter.md", "w").write("".join(sw))

# ---------- Startseite ----------
rd = ["# WildStar-Patchnotes-Wiki\n\n",
      f"Alle {len(plist)} Patchnotes von WildStar ({plist[0]['date']:%d.%m.%Y} bis {plist[-1]['date']:%d.%m.%Y}), "
      "aus dem [WildStar-Wiki auf Fandom](https://wildstar.fandom.com/wiki/Patch_notes) als Markdown aufbereitet. "
      "Gedacht als Nachschlagewerk, z. B. um Retail-Werte für Bezgelor zu prüfen.\n\n",
      "**So findest du etwas:**\n\n",
      "- [Themen](themen/README.md): alle Änderungen zu einer Klasse, einem Dungeon, Raid, System usw. auf einer Seite, chronologisch.\n",
      "- [Stichwortverzeichnis](stichwoerter.md): Fähigkeiten, Items, Gegner und Orte mit Fundstellen.\n",
      "- Zeitleiste unten: jede Patch-Seite einzeln.\n",
      "- Volltextsuche: `grep -ri \"Begriff\" patches/`.\n\n",
      "Hinweis: Die Wiki-Seiten zu 21 frühen Patches (Mai bis Juli 2014) existieren auf Fandom nicht und fehlen deshalb.\n\n",
      "## Zeitleiste\n\n| Datum | Patch | Name | Build | API |\n|---|---|---|---|---|\n"]
for p in reversed(plist):
    i = p["info"]
    rd.append(f"| {p['date']:%d.%m.%Y} | [{p['title']}](patches/{p['file']}.md) | {p['name']} | "
              f"{strip_links(i.get('build',''))} | {strip_links(i.get('api',''))} |\n")
rd.append("\n## Lizenz und Quelle\n\nDie Texte stammen aus dem [WildStar-Wiki auf Fandom](https://wildstar.fandom.com/wiki/Patch_notes) "
          "und stehen unter [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Die Autoren sind in der Versionsgeschichte "
          "der jeweiligen Fandom-Seite verzeichnet; jede Patch-Seite nennt ihre Quelle und Revision. Diese Aufbereitung (Umwandlung nach Markdown, "
          "Themen- und Stichwortseiten) steht unter derselben Lizenz. Die Patchnotes selbst stammen ursprünglich von Carbine Studios / NCSOFT. "
          f"Abgerufen am {datetime.date.today():%d.%m.%Y}.\n")
open(f"{OUT}/README.md", "w").write("".join(rd))
print(len(plist), "Patches,", len(topics), "Themen,", len(link_targets), "Stichwörter")
