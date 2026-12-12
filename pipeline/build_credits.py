#!/usr/bin/env python3
"""The game's credits ("Mitwirkende") and its voice actors on the creature pages.

The client keeps its credits as UI/credits.xml in each language archive (ClientDataEN/DE/FR). Every language has
its own cast: the English file lists the English voice actors in the group "Cast", the German one the German
actors ("Besetzung"), the French one the French actors ("Voix françaises"), each with the parts they speak
(character names like "Drusera", or race voices like "Granok Female").

Out:
  data/credits/<en|de|fr>.json   {"g": [{"n": group name, "v": 1 for the cast, "c": [[person, [title, ...]], ...]}],
                                  "links": {role, lower case: creature page id},
                                  "plain": [race and crowd voices, lower case: no link, not even to the search]}
  data/credits/voices.json       {creature page id: [[lang, actor, role], ...]}

A role becomes a link when a creature of that name exists in the same language (Creature2 names from the client,
then the Datacube page by its English name, since Jabbithole creatures have no Creature2 ID). Failing that, a
careful partial match: "Golgox" -> "Golgox the Lifecrusher", "Shaman Tugga" -> "Stew Shaman Tugga", but only
when at most three creature names fit and the role is not part of another name ("Bride of Osiric"). Race voices
("Aurin Male", "Mordeshfrau") and names too common to tell apart ("Krogg", "Murgh") get no link.

python3 pipeline/build_credits.py --client <WildStar>/Patch --unpack <bezgelor>/tools/archive/unpack.py \\
    --work <scratch> --client-json <DB-json> --en en-US.bin --de de-DE.bin --fr fr-FR.bin --data web/public/data
"""
import argparse, collections, json, os, re, subprocess, sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wslang

LANGS = {'en': 'ClientDataEN', 'de': 'ClientDataDE', 'fr': 'ClientDataFR'}
CAST = {'en': 'Cast', 'de': 'Besetzung', 'fr': 'Voix françaises'}
LIST_NAME = {'en': 'n', 'de': 'nd', 'fr': 'nf'}

# race and crowd voices: shown in the credits, never linked
GENERIC = re.compile(r'\b(male|female|mâle|femelle)$|(mann|frau)$|^(cassian|cassianer|cassianerin|cassien|cassienne|chua|bots?|'
                     r'marauder|maraudeur|exile[d]? (male|female)|verbannte|verbannter|ikthianer|ikthiens|niedergeborene.*|'
                     r'humaine? exilée?|basse lignée.*|lowborn.*|.*-kauz|vieux schnock.*|torine sisterhood|torin-schwester|'
                     r'sororité torine|francs-bots|freebot|freibot|taxi|taxi cab|announcer|ansager|annonceur|grumpel|krogg|murgh|grond|oghra|eeklu)$', re.I)
# creature names that are no character of their own: cinematics, templates, objects, books
JUNK = re.compile(r'^(gc\d|template|stub|st l\d|deprtemplate|q\d|e\d|cinematic)|placeholder|camera|kamera|\bfx\b|effekt|hologram|'
                  r'statue|door|force field|datacube|datenwürfel|infocube|chamber|secrets|geheimnisse|tales|récits|report|bericht|'
                  r'who or what|what or who|simulated|simulierter|glory unto|totem|excreter|hazard', re.I)
BEFORE = {'of', 'the', 'von', 'der', 'die', 'des', 'de', 'd', 'du', 'la', 'le', 'l'}


def norm(s):
    return re.sub(r'[^\w]+', ' ', (s or '').lower().replace('’', "'")).strip()


def read_credits(path):
    root = ET.parse(path).getroot()
    groups = []
    for g in root.iter('Group'):
        name = (g.get('Name') or '').replace('﻿', '').strip()
        rows = []
        for c in g.iter('Credit'):
            titles = [v.strip() for k, v in sorted(c.attrib.items(), key=lambda kv: (len(kv[0]), kv[0]))
                      if k.startswith('Title') and v.strip()]
            rows.append([(c.get('Person') or '').strip(), titles])
        groups.append({'n': name, 'c': rows})
    return groups


class Names:
    """creature names per language (client Creature2) and the Datacube pages behind them"""
    def __init__(s, a):
        texts = {k: wslang.read(getattr(a, k)) for k in LANGS}
        with open(os.path.join(a.client_json, 'Creature2.json'), encoding='utf-8') as fh:
            c2 = json.load(fh)
        c2 = c2 if isinstance(c2, list) else next(iter(c2.values()))
        s.by_name = {k: collections.defaultdict(set) for k in LANGS}   # lang -> normalized name -> Creature2 IDs
        s.en = {}
        for r in c2:
            t = r.get('localizedTextIdName')
            if not t:
                continue
            for k in LANGS:
                n = texts[k].get(t)
                if n:
                    s.by_name[k][norm(n)].add(r['ID'])
            s.en[r['ID']] = texts['en'].get(t)
        with open(os.path.join(a.data, 'creatures', 'list.json'), encoding='utf-8') as fh:
            lst = json.load(fh)
        col = {c: i for i, c in enumerate(lst['cols'])}
        s.pages = {k: collections.defaultdict(set) for k in LANGS}       # lang -> normalized page name -> page IDs
        for row in lst['rows']:
            for k in LANGS:
                n = row[col[LIST_NAME[k]]] if LIST_NAME[k] in col else None
                if n:
                    s.pages[k][norm(n)].add(row[col['id']])

    def pages_of(s, lang, names):
        out = set()
        for nm in names:
            out |= s.pages[lang].get(nm, set())
            for cid in s.by_name[lang].get(nm, ()):
                out |= s.pages['en'].get(norm(s.en.get(cid)), set())
        return out

    def match(s, lang, role):
        """Datacube page IDs for a role, best first; empty for race voices and unclear names"""
        if GENERIC.search(role.strip()):
            return []
        r = norm(role)
        exact = s.pages_of(lang, [r])
        if exact:
            return sorted(exact)
        rt = r.split()
        if len(r) < 4:
            return []
        hits = []
        for nm in set(s.by_name[lang]) | set(s.pages[lang]):
            if JUNK.search(nm):
                continue
            nt = nm.split()
            for i in range(len(nt) - len(rt) + 1):
                if nt[i:i + len(rt)] == rt:
                    after = nt[i + len(rt)] if i + len(rt) < len(nt) else None
                    if (i == 0 or nt[i - 1] not in BEFORE) and after != 's':
                        hits.append(nm)
                    break
        if not hits or len(hits) > 3:
            return []
        return sorted(s.pages_of(lang, hits))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--client', required=True, help='the WildStar Patch folder (ClientDataEN/DE/FR.index)')
    ap.add_argument('--unpack', required=True, help="bezgelor's tools/archive/unpack.py")
    ap.add_argument('--work', required=True, help='scratch folder; the credits files go to <work>/credits/<lang>')
    ap.add_argument('--client-json', required=True)
    ap.add_argument('--en', required=True)
    ap.add_argument('--de', required=True)
    ap.add_argument('--fr', required=True)
    ap.add_argument('--data', required=True, help='the data folder of the site (needs creatures/list.json)')
    a = ap.parse_args()
    names = Names(a)
    out = os.path.join(a.data, 'credits')
    os.makedirs(out, exist_ok=True)
    voices = collections.defaultdict(list)
    for lang, arch in LANGS.items():
        idx = os.path.join(a.client, arch + '.index')
        dst = os.path.join(a.work, 'credits', lang)
        path = os.path.join(dst, 'UI', 'credits.xml')
        if not os.path.exists(path):
            if not os.path.exists(idx):
                print(f'  {lang}: no {arch}.index, skipped', flush=True)
                continue
            subprocess.run([sys.executable, '-I', a.unpack, 'extract', idx, 'UI/credits.xml', dst], check=True)
        groups = read_credits(path)
        links, plain, roles, linked = {}, set(), 0, 0
        for g in groups:
            if g['n'] != CAST[lang]:
                continue
            g['v'] = 1
            for person, titles in g['c']:
                for role in titles:
                    roles += 1
                    if GENERIC.search(role.strip()):
                        plain.add(role.lower())
                    ids = names.match(lang, role)
                    if not ids:
                        continue
                    linked += 1
                    links[role.lower()] = ids[0]
                    for i in ids:
                        if [lang, person, role] not in voices[i]:
                            voices[i].append([lang, person, role])
        with open(os.path.join(out, lang + '.json'), 'w', encoding='utf-8') as fh:
            json.dump({'g': groups, 'links': links, 'plain': sorted(plain)}, fh, ensure_ascii=False, separators=(',', ':'))
        print(f'  credits {lang}: {sum(len(g["c"]) for g in groups)} entries, {roles} cast roles, {linked} linked', flush=True)
    with open(os.path.join(out, 'voices.json'), 'w', encoding='utf-8') as fh:
        json.dump(voices, fh, ensure_ascii=False, separators=(',', ':'))
    print(f'  voices: {len(voices)} creature pages', flush=True)


if __name__ == '__main__':
    main()
