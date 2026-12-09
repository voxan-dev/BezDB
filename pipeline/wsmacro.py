"""Resolve the client's text macros ($(creature=123), $m(item=45) ...) into names.

Quest, achievement and mission texts in the client name creatures and items through macros that the game
fills in at run time. Jabbithole stored the filled-in English text; the client keeps the macro. Resolving
them gives readable texts in every language and lets English wordings be matched to German and French.
"""
import json, os, re

MACRO = re.compile(r'\$([mp~]?)\(?([A-Za-z]+)=(\d+)\)?')  # $m = plural, $p = possessive; some texts omit the brackets
PLURAL = re.compile(r'\{p:([^}]*)\}')
GENDER = re.compile(r'\$\d*\?g/([^/;$]*)/([^/;$]*)/;')  # "$2?g/Bürger/Bürgerin/;" -> "Bürger/Bürgerin"


def gender(text):
    return GENDER.sub(lambda m: m.group(1) if m.group(1) == m.group(2) else f'{m.group(1)}/{m.group(2)}', text) if text and '?g/' in text else text
# macro kind -> (client table, name field, optional base table for Spell4 -> Spell4Base)
KINDS = {'creature': ('Creature2', 'localizedTextIdName'), 'item': ('Item2', 'localizedTextIdName'),
         'vitem': ('VirtualItem', 'localizedTextIdName'), 'schematic': ('TradeskillSchematic2', 'localizedTextIdName')}


def plural_en(s):
    """English plural the way Jabbithole wrote it: Zombie -> Zombies, Fly -> Flies, Box -> Boxes."""
    if not s or s.endswith('s'):
        return s
    if re.search(r'[^aeiou]y$', s):
        return s[:-1] + 'ies'
    if re.search(r'(x|ch|sh)$', s):
        return s + 'es'
    return s + 's'


class Macros:
    def __init__(s, client_json):
        s.ids = {}
        for kind, (table, field) in KINDS.items():
            path = os.path.join(client_json, table + '.json')
            if not os.path.exists(path):
                continue
            rows = next(iter(json.load(open(path, encoding='utf-8')).values()))
            s.ids[kind] = {r['ID']: r.get(field) for r in rows if r.get(field)}
        spath, bpath = (os.path.join(client_json, n + '.json') for n in ('Spell4', 'Spell4Base'))
        if os.path.exists(spath) and os.path.exists(bpath):
            base = {r['ID']: r.get('localizedTextIdName') for r in next(iter(json.load(open(bpath, encoding='utf-8')).values()))}
            s.ids['spell'] = {r['ID']: base.get(r.get('spell4BaseIdBaseSpell')) for r in next(iter(json.load(open(spath, encoding='utf-8')).values()))}

    def ok(s):
        return bool(s.ids)

    def resolvable(s, text):
        """True if every macro in the text names a known kind (tooltip macros like $(eff=..) are left alone)."""
        ms = MACRO.findall(text or '')
        return bool(ms) and all(k.lower() in s.ids for _, k, _ in ms)

    def resolve(s, text, texts, lang='en'):
        """Text with its macros replaced by names from `texts` (id -> string); None if a name is missing."""
        if not text:
            return text
        missing = []

        def sub(m):
            pl, kind, i = m.group(1), m.group(2).lower(), int(m.group(3))
            tid = s.ids.get(kind, {}).get(i)
            n = (texts.get(tid) or texts.get(str(tid))) if tid else None
            if not n:
                missing.append(m.group(0))
                return ''
            p = PLURAL.search(n)
            base = PLURAL.sub('', n).strip()
            if pl == 'p':
                return (base + ("'" if base.endswith('s') else "'s")) if lang == 'en' else base
            if pl:
                return p.group(1).strip() if p else plural_en(base) if lang == 'en' else base
            return base
        out = MACRO.sub(sub, text)
        return None if missing else out
