#!/usr/bin/env python3
"""Build the BezDB web data from the Jabbithole SQLite file and the extracted client texts.

python3 build_data.py --jh jh.sqlite --en en-US.bin --de de-DE.bin --client-json DB-json --out out/data

Writes, per type, list.json (columns + rows for the tables) and bucketed detail files
<n>.json, plus search.json, meta.json and ../icons.json (icon names the pages use).
"""
import argparse, json, os, re, sqlite3, sys, collections, math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wslang, wsmacro, spell_fx  # noqa: E402

JUNK = {'created_at', 'updated_at', 'origin_create', 'origin_update', 'origin_before', 'enabled', 'slug',
        'import_version', 'addon_timestamp', 'instance_hash', 'instance_key', 'last_seen_in', 'first_seen_in'}


def clean(v):
    if v is None or v == '':
        return None
    if v == 't':
        return True
    if v == 'f':
        return False
    if re.fullmatch(r'-?\d+', v):
        return int(v)
    if re.fullmatch(r'-?\d+\.\d+', v):
        return float(v)
    if v[:1] in '[{':
        try:
            return json.loads(v)
        except Exception:
            pass
    return v.replace('\\n', '\n')


def load_texts(path):
    """Texts keyed by id as a string, from a client .bin file (or a JSON {texts: {...}} dump)."""
    if path.endswith('.bin'):
        return {str(k): v for k, v in wslang.read(path).items()}
    return json.load(open(path, encoding='utf-8'))['texts']


def tidy(text):
    """Drop the client's plural markup: 'Sandalen{p:Sandalen}' -> 'Sandalen'."""
    return re.sub(r'\{[a-z]+:[^}]*\}', '', text).strip() if text else text


_ROMAN = re.compile(r'\b[IVX]+\b')


def _score(en, de, count):
    """How plausible `de` is as the translation of `en`: frequency minus penalties for
    placeholders, very different length and numbers that the English text lacks."""
    s = count
    if any(ch in de and ch not in en for ch in '%$<>'):
        s -= 5
    if len(de) > 3 * len(en) + 12 or len(en) > 3 * len(de) + 12:
        s -= 5
    if set(re.findall(r'\d+', de)) != set(re.findall(r'\d+', en)):
        s -= 3
    if set(_ROMAN.findall(de)) != set(_ROMAN.findall(en)):
        s -= 3
    return s


class Ctx:
    def __init__(s, a):
        s.db = sqlite3.connect(a.jh)
        s.db.row_factory = sqlite3.Row
        en, de = load_texts(a.en), load_texts(a.de)
        # Quest, achievement and mission texts name creatures and items through macros ($(creature=123)); Jabbithole
        # stored them filled in. Fill them in for every language too, so those wordings find their translation.
        s.mac = wsmacro.Macros(a.client_json)
        fr0 = load_texts(a.fr) if getattr(a, 'fr', None) and os.path.exists(a.fr) else None
        for t in (de, fr0 or {}):
            for k, v in t.items():
                if '?g/' in v:
                    t[k] = wsmacro.gender(v)
        if s.mac.ok():
            n = 0
            for k, v in list(en.items()):
                if '$' in v and s.mac.resolvable(v):
                    ev, dv = s.mac.resolve(v, en, 'en'), s.mac.resolve(de.get(k), de, 'de')
                    if ev:
                        en[k] = ev
                        n += 1
                        if dv:
                            de[k] = dv
                        if fr0 and fr0.get(k):
                            fv = s.mac.resolve(fr0[k], fr0, 'fr')
                            if fv:
                                fr0[k] = fv
            print('  texts with filled-in macros:', n, flush=True)
        # English text -> German text. The client has no key from a Jabbithole name to a text id,
        # so names are matched by their English wording. Where one wording has several German
        # texts, the most frequent plausible one wins (see _score).
        cand = collections.defaultdict(collections.Counter)
        for k, v in en.items():
            d = de.get(k)
            if d and v and d != v:
                cand[v][d] += 1
        s.tr = {v: max(c.items(), key=lambda kv: _score(v, *kv))[0] for v, c in cand.items()}
        s.tr = {v: tidy(d) for v, d in s.tr.items() if _score(v, d, 1) > -2}
        s.trn = {}
        for k, v in s.tr.items():
            s.trn.setdefault(k.strip().lower(), v)
        s.en, s.dex = en, de
        # French (optional): keyed by the (English, German) pair of the same text id, which tells apart
        # English wordings that have several translations; plain English wording as the fallback.
        s.trf_pair, s.trf_en = {}, {}
        if fr0:
            fr = fr0
            cp, ce = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
            for k, v in en.items():
                f = fr.get(k)
                if not (f and v):
                    continue
                cp[(v, de.get(k))][f] += 1
                ce[v][f] += 1
            pick = lambda v, c: tidy(max(c.items(), key=lambda kv: _score(v, *kv))[0])  # noqa: E731
            s.trf_pair = {k: pick(k[0], c) for k, c in cp.items()}
            s.trf_en = {v: pick(v, c) for v, c in ce.items()}
            print('  French texts:', len(fr), flush=True)
        s.client = a.client_json
        s.direct = {}  # (type, jabbithole id) -> German text from the matching client row
        s.out = a.out
        s.icons = set()
        s.names = {}  # (type, id) -> ref

    def q(s, sql, *p):
        return s.db.execute(sql, p).fetchall()

    def de(s, en):
        if not en:
            return None
        return s.tr.get(en) or s.trn.get(en.strip().lower())

    def fr(s, en, de=None):
        """French text for an English (and, if known, German) text."""
        if not en:
            return None
        return s.trf_pair.get((en, de)) or s.trf_en.get(en) or s.trf_en.get(en.strip())

    def client_rows(s, name):
        path = os.path.join(s.client, name + '.json')
        if not os.path.exists(path):
            return {}
        d = json.load(open(path, encoding='utf-8'))
        return {r['ID']: r for r in next(iter(d.values()))}

    def load_direct(s, t, table, client, field, via=None):
        """German names for a Jabbithole table through its game_id and the client table."""
        rows = s.client_rows(client)
        if via:  # e.g. Spell4 -> Spell4Base
            base = s.client_rows(via[0])
            rows = {k: base.get(r.get(via[1])) for k, r in rows.items()}
        same = total = 0
        found = {}
        for r in s.q(f'select id, game_id, name from {table} where game_id is not null'):
            cr = rows.get(int(r['game_id']))
            if not cr or not cr.get(field):
                continue
            en, de = s.en.get(str(cr[field])), s.dex.get(str(cr[field]))
            total += 1
            same += en == r['name']
            if de:
                found[(t, int(r['id']))] = tidy(de)
        ok = total and same / total >= 0.5  # a wrong ID mapping shows up as names that never agree
        if ok:
            s.direct.update(found)
        print(f'  direct {t}: {total} rows, {same} same English name{"" if ok else " -> not used"}', flush=True)

    def de_of(s, t, jid, en):
        return s.direct.get((t, jid)) or s.de(en)

    def icon(s, name):
        if not name:
            return None
        name = name.lower().split(':')[-1]
        s.icons.add(name)
        return name

    def ref(s, t, i, **extra):
        r = s.names.get((t, i))
        if not r:
            return None
        r = dict(r)
        r.update({k: v for k, v in extra.items() if v not in (None, 0, False, '')})
        return {k: v for k, v in r.items() if v is not None}


def rowdict(r, drop=()):
    out = {}
    for k in r.keys():
        if k in JUNK or k in drop or k.endswith('_count') or k.endswith('_sum'):
            continue
        v = clean(r[k])
        if v in (None, False, 0, [], {}):
            continue
        out[k] = v
    return out


# German field -> (English fields, French field): every record that carries a German text also gets the French one
FR_KEYS = {'nd': (('n',), 'nf'), 'fd': (('flavor',), 'ff'), 'dd': (('description',), 'df'),
           'sd': (('summary', 'summary_text', 'qsummary'), 'sf'), 'fmd': (('format',), 'fmf')}
CTX = None


def add_french(o):
    if isinstance(o, list):
        for x in o:
            add_french(x)
    elif isinstance(o, dict):
        for x in list(o.values()):
            if isinstance(x, (list, dict)):
                add_french(x)
        if CTX is None or not CTX.trf_en:
            return
        for dk, (eks, fk) in FR_KEYS.items():
            if fk in o:
                continue
            en = next((o[e] for e in eks if isinstance(o.get(e), str) and o.get(e)), None)
            if en and (dk in o or dk == 'nd'):
                f = CTX.fr(en, o.get(dk))
                if f:
                    o[fk] = f


def dump(obj, path):
    add_french(obj)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))


def write(ctx, t, cols, rows, details):
    d = os.path.join(ctx.out, t)
    os.makedirs(d, exist_ok=True)
    if ctx.trf_en and 'nd' in cols and 'nf' not in cols:
        ni, di = cols.index('n'), cols.index('nd')
        cols = cols + ['nf']
        rows = [r + [ctx.fr(r[ni], r[di])] for r in rows]
    dump({'cols': cols, 'rows': rows}, os.path.join(d, 'list.json'))
    nb = max(1, math.ceil(len(details) / 400))
    buckets = collections.defaultdict(dict)
    for i, v in details.items():
        buckets[i % nb][i] = {k: x for k, x in v.items() if x not in (None, [], {})}
    for b, v in buckets.items():
        dump(v, os.path.join(d, f'{b}.json'))
    print(t, len(rows), 'rows', nb, 'buckets', flush=True)
    return {'count': len(rows), 'buckets': nb, 'cols': cols}


def faction(r):
    ex, do = r['is_exile'] == 't', r['is_dominion'] == 't'
    return 'B' if ex and do else 'E' if ex else 'D' if do else None


def generic(ctx, meta, t, sql, cols, listfn, detfn, drop=()):
    rows, det = [], {}
    for r in ctx.q(sql):
        i = int(r['id'])
        n = ctx.names.get((t, i), {})
        rows.append([i, n.get('n') or r['name'], n.get('nd')] + listfn(r))
        d = rowdict(r, drop=('id',) + tuple(drop))
        d.update({'id': i, 'n': n.get('n'), 'nd': n.get('nd')})
        detfn(r, d)
        det[i] = d
    meta['types'][t] = write(ctx, t, cols, rows, det)


def item_tree(rows):
    """Menu tree for items: family -> category -> {n: count, s: {slot: count}, t: {type: count}} (row layout as in the items list)."""
    tree = {}
    for r in rows:
        fam, cat, typ, slot = r[5], r[6], r[7], r[8]
        if fam is None or cat is None:
            continue
        c = tree.setdefault(str(fam), {}).setdefault(str(cat), {'n': 0, 's': {}, 't': {}})
        c['n'] += 1
        if slot is not None:
            c['s'][str(slot)] = c['s'].get(str(slot), 0) + 1
        if typ is not None:
            c['t'][str(typ)] = c['t'].get(str(typ), 0) + 1
    return tree


PLACEHOLDER = re.compile(r'^Item(Family|Category|Type)-\d+$')


def fix_item_names(lk, rows):
    """Use the names the game shows in item tooltips where the category table has internal ones.

    - Weapon categories carry old internal names (e.g. "Weapon - Paddles"); the tooltip shows the item type ("Resonators").
    - Categories without a name ("ItemCategory-7") take their family's name, types without one ("ItemType-180") their category's.
    """
    fams, typs = {}, {}
    for r in rows:
        fam, cat, typ = r[5], r[6], r[7]
        if cat is None:
            continue
        fams.setdefault(cat, collections.Counter())[fam] += 1
        typs.setdefault(cat, collections.Counter())[typ] += 1
    cats, types, families = lk['item_categories'], lk['item_types'], lk['item_families']
    keys = ('n', 'nd')  # French is added later from these (add_french)
    for cat, c in cats.items():
        if cat not in typs:
            continue
        typ, n = typs[cat].most_common(1)[0]
        t = types.get(typ)
        if c['n'].startswith('Weapon - ') and t and not PLACEHOLDER.match(t['n']) and n >= .95 * sum(typs[cat].values()):
            for k in keys:
                if t.get(k):
                    c[k] = t[k]
            c.pop('nf', None)
        elif PLACEHOLDER.match(c['n']):
            f = families.get(fams[cat].most_common(1)[0][0])
            if f and not PLACEHOLDER.match(f['n']):
                for k in keys:
                    c[k] = f.get(k)
                c.pop('nf', None)
    for cat, tc in typs.items():
        c = cats.get(cat)
        for typ in tc:
            t = types.get(typ)
            if t and c and PLACEHOLDER.match(t['n']) and not PLACEHOLDER.match(c['n']):
                for k in keys:
                    t[k] = c.get(k)
                t.pop('nf', None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jh', required=True)
    ap.add_argument('--en', required=True)
    ap.add_argument('--de', required=True)
    ap.add_argument('--fr', help='fr-FR.bin (optional): adds French texts (nf, ff, df, sf, fmf)')
    ap.add_argument('--client-json', required=True, help='client tables as JSON (tbl_extractor --batch output)')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    global CTX
    ctx = Ctx(a)
    CTX = ctx
    for args in (('lk:item_families', 'item_families', 'Item2Family', 'localizedTextId'),
                 ('lk:item_categories', 'item_categories', 'Item2Category', 'localizedTextId'),
                 ('lk:item_types', 'item_types', 'Item2Type', 'localizedTextId'),
                 ('lk:housing_decor_types', 'housing_decor_types', 'HousingDecorType', 'localizedTextId'),
                 ('lk:quest_categories', 'quest_categories', 'QuestCategory', 'localizedTextIdTitle'),
                 ('items', 'items', 'Item2', 'localizedTextIdName'),
                 ('quests', 'quests', 'Quest2', 'localizedTextIdTitle'),
                 ('achievements', 'achievements', 'Achievement', 'localizedTextIdTitle'),
                 ('challenges', 'challenges', 'Challenge', 'localizedTextIdName'),
                 ('events', 'public_events', 'PublicEvent', 'localizedTextIdName'),
                 ('missions', 'path_missions', 'PathMission', 'localizedTextIdName'),
                 ('episodes', 'path_episodes', 'PathEpisode', 'localizedTextIdName'),
                 ('datacubes', 'datacubes', 'Datacube', 'localizedTextIdTitle'),
                 ('schematics', 'schematics', 'TradeskillSchematic2', 'localizedTextIdName'),
                 ('decor', 'housing_decors', 'HousingDecorInfo', 'localizedTextIdName'),
                 ('enhancements', 'housing_enhancements', 'HousingPlugItem', 'localizedTextIdName'),
                 ('factions', 'factions', 'Faction2', 'localizedTextIdName')):
        ctx.load_direct(*args)
    ctx.load_direct('spells', 'spells', 'Spell4', 'localizedTextIdName', via=('Spell4Base', 'spell4BaseIdBaseSpell'))
    os.makedirs(a.out, exist_ok=True)
    q = ctx.q
    lk = {}

    def lookup(table, name=None):
        m = {int(r['id']): {'n': r['name'], 'nd': ctx.de_of('lk:' + table, int(r['id']), r['name'])} for r in q(f'select id,name from {table}')}
        lk[name or table] = m
        return m

    lookup('item_families'); lookup('item_categories'); lookup('item_types'); lookup('item_slots')
    lookup('zones'); qcat = lookup('quest_categories'); qep = lookup('quest_episodes')
    paths = lookup('player_paths'); classes = lookup('player_classes'); tskills = lookup('tradeskills')
    dtypes = lookup('housing_decor_types'); achg = lookup('achievement_groups')
    lookup('currencies')
    # client wording that reads wrong in German: the chest slot is "Brust", not "Truhe" (box)
    for (t, i), nd in {('item_slots', 7): 'Brust'}.items():
        if i in lk.get(t, {}):
            lk[t][i]['nd'] = nd
    # zone maps: Jabbithole zone id -> [map folder, west, north, east, south] (world units)
    zmaps = {int(r['id']): [r['mapasset'].lower(), int(r['bound_west']), int(r['bound_north']), int(r['bound_east']), int(r['bound_south'])]
             for r in q('select * from zones') if r['mapasset'] and r['bound_west'] not in (None, '')}

    def onmap(d, zone_id, pts):
        # keep the points inside the zone's bounds (plus a margin) and attach its map
        m = zmaps.get(int(zone_id)) if zone_id else None
        if not m or not pts:
            return
        _, w, n, e, s = m
        inside = [p for p in pts if w - 50 <= p[0] <= e + 50 and n - 50 <= p[1] <= s + 50]
        if inside:
            d['map'] = m
            d['mapPts'] = len(inside)

    # ---- name registry (refs) ----
    item_gid = {}
    for r in q('select id,game_id,name,icon,quality from items'):
        item_gid[int(r['id'])] = int(r['game_id'])
        ctx.names[('items', int(r['game_id']))] = {'t': 'items', 'id': int(r['game_id']), 'n': r['name'], 'nd': ctx.de_of('items', int(r['id']), r['name']),
                                                   'i': ctx.icon(r['icon']), 'q': clean(r['quality'])}
    spell_icon = {}
    for r in q('select id,name,icon from spells'):
        spell_icon[int(r['id'])] = r['icon']
        ctx.names[('spells', int(r['id']))] = {'t': 'spells', 'id': int(r['id']), 'n': r['name'], 'nd': ctx.de_of('spells', int(r['id']), r['name']), 'i': ctx.icon(r['icon'])}
    simple = {'creatures': 'creatures', 'quests': 'quests', 'challenges': 'challenges', 'events': 'public_events',
              'episodes': 'path_episodes', 'missions': 'path_missions', 'schematics': 'schematics', 'achievements': 'achievements',
              'datacubes': 'datacubes', 'titles': 'titles', 'dyes': 'dyes', 'factions': 'factions', 'currencies': 'currencies',
              'zones': 'zones', 'pets': 'pets', 'mounts': 'mounts', 'flairs': 'flairs', 'decor': 'housing_decors',
              'enhancements': 'housing_enhancements', 'skies': 'housing_skies'}
    for t, table in simple.items():
        for r in q(f'select * from {table}'):
            ic = None
            keys = r.keys()
            if 'icon' in keys:
                ic = ctx.icon(r['icon'])
            elif 'spell_id' in keys and r['spell_id']:
                ic = ctx.icon(spell_icon.get(int(r['spell_id'])))
            if t in ('decor', 'schematics') and r['item_id']:
                ir = ctx.names.get(('items', item_gid.get(int(r['item_id']))))
                ic = ir and ir['i']
            ctx.names[(t, int(r['id']))] = {'t': t, 'id': int(r['id']), 'n': r['name'], 'nd': ctx.de_of(t, int(r['id']), r['name']), 'i': ic}
    for r in q('select c.id, q.name from contracts c left join quests q on q.id=c.quest_id'):
        ctx.names[('contracts', int(r['id']))] = {'t': 'contracts', 'id': int(r['id']), 'n': r['name'] or f"Contract {r['id']}", 'nd': ctx.de(r['name'])}

    def IT(jid, **extra):
        if not jid:
            return None
        return ctx.ref('items', item_gid.get(int(jid)), **extra)

    def REF(t, i, **extra):
        return ctx.ref(t, int(i), **extra) if i else None

    meta = {'types': {}, 'lookups': lk}
    # damage, heal and shield effects of each spell (Spell4Effects) and its telegraphs, by Jabbithole spell id
    sfx = spell_fx.load(a.client_json)
    jfx = {}
    if sfx.ok():
        for r in q('select id, game_id from spells where game_id is not null'):
            f = sfx.of(int(r['game_id']))
            if f:
                jfx[int(r['id'])] = f
        dump(sfx.consts(), os.path.join(a.out, 'dmg.json'))
        print('  spells with effects:', len(jfx), flush=True)
    # what the damage formula needs of a creature that casts a spell (Jabbithole's recorded stats)
    cstat = {}
    for r in q('select id, level_min, level_max, assault_power, support_power, health_max from creatures'):
        cstat[int(r['id'])] = {'lv': clean(r['level_max']) or clean(r['level_min']), 'ap': clean(r['assault_power']),
                               'spw': clean(r['support_power']), 'hp': clean(r['health_max'])}

    def rel(sql, mk, *p):
        out = collections.defaultdict(list)
        for r in q(sql, *p):
            if r[0] is None:
                continue
            v = mk(r)
            if v:
                out[int(r[0])].append(v)
        return out

    # ---- items ----
    drops = rel('select item_id, creature_id, drop_times from item_drops order by cast(drop_times as int) desc',
                lambda r: REF('creatures', r[1], c=clean(r[2])))
    vend = rel('select item_id, creature_id, main_price, main_currency_id, alt_price, alt_currency_id from vendor_items',
               lambda r: REF('creatures', r[1], p=clean(r[2]), cu=clean(r[3]), ap=clean(r[4]), acu=clean(r[5])))
    qrew = rel('select item_id, quest_id, amount from quest_reward_items', lambda r: REF('quests', r[1], a=clean(r[2])))
    cin = rel('select contained_item_id, container_item_id, drop_times from item_containers', lambda r: IT(r[1], c=clean(r[2])))
    cont = rel('select container_item_id, contained_item_id, drop_times from item_containers order by cast(drop_times as int) desc',
               lambda r: IT(r[1], c=clean(r[2])))
    salv = rel('select original_item_id, salvaged_item_id, drop_times from item_salvages', lambda r: IT(r[1], c=clean(r[2])))
    salvf = rel('select salvaged_item_id, original_item_id, drop_times from item_salvages', lambda r: IT(r[1], c=clean(r[2])))
    mats = rel('select item_id, schematic_id, amount from schematic_materials', lambda r: REF('schematics', r[1], a=clean(r[2])))
    crafted = rel('select item_id, id from schematics where item_id is not null', lambda r: REF('schematics', r[1]))
    chal = rel('select item_id, challenge_id, tier from challenge_reward_items', lambda r: REF('challenges', r[1], tier=clean(r[2])))
    effects = rel('select item_id, spell_id, name, on_equip, on_use, on_proc from item_effects',
                  lambda r: {'n': r[2], 'nd': ctx.de(r[2]), 's': REF('spells', r[1]),
                             'k': 'equip' if r[3] == 't' else 'use' if r[4] == 't' else 'proc' if r[5] == 't' else None})
    clsreq = rel('select item_id, player_class_id from item_class_requirements', lambda r: classes.get(int(r[1])))
    decor_of = {int(r['item_id']): int(r['id']) for r in q('select id,item_id from housing_decors where item_id is not null')}
    facrew = rel('select item_id, faction_id, required_reputation from faction_reward_items', lambda r: REF('factions', r[1], rep=clean(r[2])))
    epr = rel('select item_id, path_episode_id, amount from path_episode_rewards', lambda r: REF('episodes', r[1]))
    attrs = {int(r['id']): {'n': r['name'], 'nd': ctx.de(r['name'])} for r in q('select id,name from attributes')}
    lk['attributes'] = attrs
    iattr = rel('select item_id, attribute_id, attribute_bonus, is_innate from item_instance_attributes order by cast("order" as int)',
                lambda r: {'a': clean(r[1]), 'v': clean(r[2]), 'innate': clean(r[3])})
    cols = ['id', 'n', 'nd', 'i', 'q', 'fam', 'cat', 'typ', 'slot', 'lvl', 'ilvl', 'src']
    rows, det = [], {}
    SRC = (('d', drops), ('v', vend), ('q', qrew), ('c', crafted), ('b', cin), ('h', chal), ('f', facrew), ('s', salvf))
    for r in q('select * from items'):
        jid, gid = int(r['id']), int(r['game_id'])
        src = ''.join(k for k, m in SRC if jid in m)
        nd = ctx.names[('items', gid)]['nd']
        rows.append([gid, r['name'], nd, ctx.icon(r['icon']), clean(r['quality']), clean(r['item_family_id']),
                     clean(r['item_category_id']), clean(r['item_type_id']), clean(r['item_slot_id']), clean(r['required_level']),
                     clean(r['effective_level']), src])
        d = rowdict(r, drop=('id', 'name', 'icon', 'game_id', 'root_item_id'))
        d.update({'id': gid, 'jid': jid, 'n': r['name'], 'nd': nd, 'i': ctx.icon(r['icon']), 'fd': ctx.de(r['flavor'])})
        for key, m, cap in (('drops', drops, 60), ('vendors', vend, 40), ('quests', qrew, 40), ('containedIn', cin, 40), ('contains', cont, 120),
                            ('salvage', salv, 40), ('salvagedFrom', salvf, 40), ('usedIn', mats, 60), ('craftedBy', crafted, 10),
                            ('challenges', chal, 30), ('effects', effects, 20), ('classes', clsreq, 6), ('factionRewards', facrew, 10),
                            ('episodes', epr, 10), ('attrs', iattr, 20)):
            if jid in m:
                d[key] = m[jid][:cap]
                if len(m[jid]) > cap:
                    d[key + 'N'] = len(m[jid])
        if jid in decor_of:
            d['decor'] = REF('decor', decor_of[jid])
        det[gid] = d
    meta['types']['items'] = write(ctx, 'items', cols, rows, det)
    meta['itemTree'] = item_tree(rows)
    fix_item_names(lk, rows)
    del drops, vend, cin, cont, salv, salvf, iattr, det, rows

    # ---- creatures ----
    cdrops = rel('select creature_id, item_id, drop_times from item_drops order by cast(drop_times as int) desc', lambda r: IT(r[1], c=clean(r[2])))
    cvend = rel('select creature_id, item_id, main_price, main_currency_id, alt_price, alt_currency_id from vendor_items',
                lambda r: IT(r[1], p=clean(r[2]), cu=clean(r[3]), ap=clean(r[4]), acu=clean(r[5])))
    cspells = rel('select creature_id, spell_id from creature_spells',
                  lambda r: REF('spells', r[1], fx=(jfx.get(int(r[1])) or {}).get('e')))
    qstart = rel('select creature_id, quest_id from quest_starter_creatures', lambda r: REF('quests', r[1]))
    qfin = rel('select creature_id, quest_id from quest_finisher_creatures', lambda r: REF('quests', r[1]))
    qobj = rel('select creature_id, quest_id from quest_creatures', lambda r: REF('quests', r[1]))
    cchal = rel('select creature_id, challenge_id from challenge_creatures', lambda r: REF('challenges', r[1]))
    cev = rel('select creature_id, public_event_id from public_event_creatures', lambda r: REF('events', r[1]))
    cmis = rel('select creature_id, path_mission_id from path_mission_creatures', lambda r: REF('missions', r[1]))
    coords = collections.defaultdict(list)
    for r in q("select location_id,x,z from coordinates where location_type='Creature'"):
        lst = coords[int(r[0])]
        if len(lst) < 150:
            lst.append([round(float(r[1])), round(float(r[2]))])
    cols = ['id', 'n', 'nd', 'zone', 'lmin', 'lmax', 'rank', 'elite', 'flags', 'drops']
    rows, det = [], {}
    FLAGS = (('v', 'is_vendor'), ('t', 'is_trainer'), ('r', 'is_rare'), ('h', 'is_harvestable'), ('x', 'is_veteran'))
    for r in q('select * from creatures'):
        cid = int(r['id'])
        fl = ''.join(k for k, c in FLAGS if r[c] == 't') + ('q' if cid in qstart else '') + ('o' if r['creature_or_object'] == 'object' else '')
        rows.append([cid, r['name'], ctx.de(r['name']), clean(r['zone_id']), clean(r['level_min']), clean(r['level_max']),
                     clean(r['rank']), clean(r['eliteness']), fl, len(cdrops.get(cid, []))])
        d = rowdict(r, drop=('id', 'name'))
        d.update({'id': cid, 'n': r['name'], 'nd': ctx.de(r['name'])})
        if r['zone_id']:
            d['zone'] = REF('zones', r['zone_id'])
        for key, m, cap in (('drops', cdrops, 150), ('sells', cvend, 200), ('spells', cspells, 60), ('starts', qstart, 60),
                            ('finishes', qfin, 60), ('questTarget', qobj, 60), ('challenges', cchal, 20), ('events', cev, 20),
                            ('missions', cmis, 20)):
            if cid in m:
                d[key] = m[cid][:cap]
                if len(m[cid]) > cap:
                    d[key + 'N'] = len(m[cid])
        if cid in coords:
            d['coords'] = coords[cid]
            onmap(d, r['zone_id'], coords[cid])
        det[cid] = d
    meta['types']['creatures'] = write(ctx, 'creatures', cols, rows, det)
    del cdrops, cvend, coords, det, rows

    # ---- quests ----
    qzones = rel('select quest_id, zone_id from quest_zones', lambda r: REF('zones', r[1]))
    qobjs = rel('select quest_id, text from quest_objectives order by cast("order" as int)', lambda r: {'n': r[1], 'nd': ctx.de(r[1])})
    qritems = rel('select quest_id, item_id, amount, fixed_reward from quest_reward_items', lambda r: IT(r[1], a=clean(r[2]), fixed=clean(r[3])))
    qrcur = rel('select quest_id, currency_id, amount from quest_reward_currencies', lambda r: REF('currencies', r[1], a=clean(r[2])))
    qrrep = rel('select r.quest_id, rr.faction_id, r.amount from quest_reward_reputations r join reputation_rewards rr on rr.id=r.reputation_reward_id',
                lambda r: REF('factions', r[1], a=clean(r[2])))
    qgiv = rel('select quest_id, creature_id from quest_starter_creatures', lambda r: REF('creatures', r[1]))
    qend = rel('select quest_id, creature_id from quest_finisher_creatures', lambda r: REF('creatures', r[1]))
    qtgt = rel('select quest_id, creature_id from quest_creatures', lambda r: REF('creatures', r[1]))
    cols = ['id', 'n', 'nd', 'lvl', 'min', 'cat', 'ep', 'zone', 'fac', 'kind']
    rows, det = [], {}
    for r in q('select * from quests'):
        i = int(r['id'])
        z = qzones.get(i, [None])[0]
        kind = 'contract' if r['is_contract'] == 't' else 'path' if r['is_path'] == 't' else 'imbue' if r['is_imbuement'] == 't' else None
        nd = ctx.names[('quests', i)]['nd']
        rows.append([i, r['name'], nd, clean(r['level']), clean(r['min_level']), clean(r['quest_category_id']),
                     clean(r['quest_episode_id']), z and z['id'], faction(r), kind])
        d = rowdict(r, drop=('id', 'name', 'reward_cache'))
        d.update({'id': i, 'n': r['name'], 'nd': nd, 'sd': ctx.de(r['summary'])})
        if r['quest_category_id']:
            d['category'] = qcat.get(int(r['quest_category_id']))
        if r['quest_episode_id']:
            d['episode'] = qep.get(int(r['quest_episode_id']))
        for key, m in (('zones', qzones), ('objectives', qobjs), ('rewardItems', qritems), ('rewardCurrencies', qrcur),
                       ('rewardRep', qrrep), ('givers', qgiv), ('finishers', qend), ('targets', qtgt)):
            if i in m:
                d[key] = m[i][:80]
        det[i] = d
    meta['types']['quests'] = write(ctx, 'quests', cols, rows, det)

    # ---- contracts ----
    ccre = rel('select quest_id, creature_id from contract_creatures', lambda r: REF('creatures', r[1]))
    cols = ['id', 'n', 'nd', 'quality', 'ctype', 'track', 'xp', 'fac']
    rows, det = [], {}
    for r in q('select c.*, q.name as qname, q.summary as qsummary from contracts c left join quests q on q.id=c.quest_id'):
        i = int(r['id'])
        qn = ctx.names.get(('quests', int(r['quest_id']))) if r['quest_id'] else None
        rows.append([i, r['qname'], qn and qn['nd'], clean(r['quality']), clean(r['contract_type']), clean(r['reward_track_type']),
                     clean(r['xp']), faction(r)])
        d = rowdict(r, drop=('id',))
        d.update({'id': i, 'n': r['qname'], 'nd': qn and qn['nd'], 'sd': ctx.de(r['qsummary']), 'quest': REF('quests', r['quest_id'])})
        if r['quest_id'] and int(r['quest_id']) in ccre:
            d['targets'] = ccre[int(r['quest_id'])][:60]
        det[i] = d
    meta['types']['contracts'] = write(ctx, 'contracts', cols, rows, det)
    rewards = []
    for r in q('select * from contract_rewards'):
        rewards.append({'ctype': clean(r['contract_type']), 'tier': clean(r['tier']), 'cost': clean(r['cost']), 'a': clean(r['amount']),
                        'item': IT(r['item_id']), 'casque': r['is_casque'] == 't', 'fac': faction(r)})
    dump(rewards, os.path.join(a.out, 'contracts', 'rewards.json'))

    # ---- challenges ----
    chitems = rel('select challenge_id, item_id, tier from challenge_reward_items', lambda r: IT(r[1], tier=clean(r[2])))
    chcre = rel('select challenge_id, creature_id from challenge_creatures', lambda r: REF('creatures', r[1]))
    chco = rel("select location_id, x, z from coordinates where location_type='Challenge'", lambda r: [round(float(r[1])), round(float(r[2]))])
    generic(ctx, meta, 'challenges', 'select * from challenges', ['id', 'n', 'nd', 'zone', 'ctype', 'timed', 'fac'],
            lambda r: [clean(r['zone_id']), clean(r['challenge_type']), r['is_timed'] == 't', faction(r)],
            lambda r, d: d.update(zone=REF('zones', r['zone_id']), rewards=chitems.get(int(r['id']), [])[:60],
                                  creatures=chcre.get(int(r['id']), [])[:40], coords=chco.get(int(r['id']), [])[:20], dd=ctx.de(r['description'])) or onmap(d, r['zone_id'], d['coords']))
    # ---- public events ----
    pez = rel('select public_event_id, zone_id from public_event_zones', lambda r: REF('zones', r[1]))
    peo = rel('select public_event_id, text from public_event_objectives', lambda r: {'n': r[1], 'nd': ctx.de(r[1])})
    pec = rel('select public_event_id, creature_id from public_event_creatures', lambda r: REF('creatures', r[1]))
    generic(ctx, meta, 'events', 'select * from public_events', ['id', 'n', 'nd', 'zone', 'etype', 'fac'],
            lambda r: [clean(r['real_zone_id']), clean(r['event_type']), faction(r)],
            lambda r, d: d.update(zone=REF('zones', r['real_zone_id']), zones=pez.get(int(r['id']), []),
                                  objectives=peo.get(int(r['id']), [])[:40], creatures=pec.get(int(r['id']), [])[:60]))
    # ---- path episodes / missions ----
    epm = rel('select path_episode_id, path_mission_id from path_episode_missions', lambda r: REF('missions', r[1]))
    epz = rel('select path_episode_id, zone_id from path_episode_zones', lambda r: REF('zones', r[1]))
    epr2 = rel('select path_episode_id, item_id, amount from path_episode_rewards', lambda r: IT(r[1], a=clean(r[2])))
    generic(ctx, meta, 'episodes', 'select * from path_episodes', ['id', 'n', 'nd', 'path', 'zone', 'fac'],
            lambda r: [clean(r['player_path_id']), r['world_zone'], faction(r)],
            lambda r, d: d.update(path=paths.get(int(r['player_path_id'])) if r['player_path_id'] else None, missions=epm.get(int(r['id']), []),
                                  zones=epz.get(int(r['id']), []), rewards=epr2.get(int(r['id']), []), sd=ctx.de(r['summary'])))
    mep = rel('select path_mission_id, path_episode_id from path_episode_missions', lambda r: REF('episodes', r[1]))
    mcr = rel('select path_mission_id, creature_id from path_mission_creatures', lambda r: REF('creatures', r[1]))
    mco = rel("select location_id, x, z from coordinates where location_type='PathMission'", lambda r: [round(float(r[1])), round(float(r[2]))])
    generic(ctx, meta, 'missions', 'select * from path_missions', ['id', 'n', 'nd', 'path', 'zone', 'mtype', 'xp', 'fac'],
            lambda r: [clean(r['player_path_id']), clean(r['real_zone_id']), clean(r['mission_type']), clean(r['xp']), faction(r)],
            lambda r, d: d.update(path=paths.get(int(r['player_path_id'])) if r['player_path_id'] else None, zone=REF('zones', r['real_zone_id']),
                                  episodes=mep.get(int(r['id']), []), creatures=mcr.get(int(r['id']), [])[:40], coords=mco.get(int(r['id']), [])[:40],
                                  sd=ctx.de(r['summary_text'])) or onmap(d, r['real_zone_id'], d['coords']))
    # ---- spells ----
    scr = rel('select spell_id, creature_id from creature_spells', lambda r: REF('creatures', r[1], **cstat.get(int(r[1]), {})))
    sit = rel('select spell_id, item_id from item_effects', lambda r: IT(r[1]))
    generic(ctx, meta, 'spells', 'select * from spells', ['id', 'n', 'nd', 'i', 'tier', 'cls', 'cast', 'school'],
            lambda r: [ctx.icon(r['icon']), clean(r['tier']), clean(r['classid']), r['castinfo'], clean(r['school'])],
            lambda r, d: d.update(i=ctx.icon(r['icon']), creatures=scr.get(int(r['id']), [])[:60], items=sit.get(int(r['id']), [])[:40],
                                  fd=ctx.de(r['flavor']), fx=jfx.get(int(r['id']))))
    # ---- schematics ----
    smat = rel('select schematic_id, item_id, amount from schematic_materials', lambda r: IT(r[1], a=clean(r[2])))
    generic(ctx, meta, 'schematics', 'select * from schematics', ['id', 'n', 'nd', 'i', 'skill', 'tier', 'q'],
            lambda r: [(IT(r['item_id']) or {}).get('i'), clean(r['tradeskill_id']), clean(r['tier']), (IT(r['item_id']) or {}).get('q')],
            lambda r, d: d.update(item=IT(r['item_id']), skill=tskills.get(int(r['tradeskill_id'])) if r['tradeskill_id'] else None,
                                  materials=smat.get(int(r['id']), []), parent=REF('schematics', r['parent_schematic_id'])),
            drop=('material_cache', 'preview_data'))
    # ---- achievements, datacubes, titles, dyes, factions, currencies ----
    atit = rel('select achievement_id, title_id from achievement_titles', lambda r: REF('titles', r[1]))
    generic(ctx, meta, 'achievements', 'select * from achievements', ['id', 'n', 'nd', 'grp', 'pts', 'fac', 'guild'],
            lambda r: [clean(r['achievement_group_id']), clean(r['points']), faction(r), r['is_guild'] == 't'],
            lambda r, d: d.update(group=achg.get(int(r['achievement_group_id'])) if r['achievement_group_id'] else None,
                                  titles=atit.get(int(r['id']), []), dd=ctx.de(r['description'])))
    generic(ctx, meta, 'datacubes', 'select * from datacubes', ['id', 'n', 'nd', 'dtype', 'vol'],
            lambda r: [clean(r['datacube_type']), r['volume_name']], lambda r, d: d.update(dd=ctx.de(r['description'])))
    tach = rel('select title_id, achievement_id from achievement_titles', lambda r: REF('achievements', r[1]))
    generic(ctx, meta, 'titles', 'select * from titles', ['id', 'n', 'nd', 'grp', 'fac'], lambda r: [r['group'], faction(r)],
            lambda r, d: d.update(achievements=tach.get(int(r['id']), []), fmd=ctx.de(r['format'])))
    generic(ctx, meta, 'dyes', 'select * from dyes', ['id', 'n', 'nd', 'ramp'], lambda r: [clean(r['ramp_id'])], lambda r, d: None)
    frew = rel('select faction_id, item_id, required_reputation from faction_reward_items', lambda r: IT(r[1], rep=clean(r[2])))
    generic(ctx, meta, 'factions', 'select * from factions', ['id', 'n', 'nd', 'grp', 'parent', 'fac'],
            lambda r: [r['group'], r['parent'], faction(r)], lambda r, d: d.update(rewards=frew.get(int(r['id']), [])))
    cuv = rel('select main_currency_id, item_id, creature_id, main_price from vendor_items',
              lambda r: IT(r[1], p=clean(r[3]), by=REF('creatures', r[2])))
    generic(ctx, meta, 'currencies', 'select * from currencies', ['id', 'n', 'nd', 'i'], lambda r: [ctx.icon(r['icon'])],
            lambda r, d: d.update(i=ctx.icon(r['icon']), buys=cuv.get(int(r['id']), [])[:150], dd=ctx.de(r['description'])))
    zcre = rel('select zone_id, id from creatures', lambda r: REF('creatures', r[1]))
    zq = rel('select zone_id, quest_id from quest_zones', lambda r: REF('quests', r[1]))
    zch = rel('select zone_id, id from challenges', lambda r: REF('challenges', r[1]))
    zev = rel('select zone_id, public_event_id from public_event_zones', lambda r: REF('events', r[1]))
    generic(ctx, meta, 'zones', 'select * from zones', ['id', 'n', 'nd', 'dungeon', 'adventure', 'pvp', 'cre', 'qst'],
            lambda r: [r['is_dungeon'] == 't', r['is_adventure'] == 't', r['is_pvp'] == 't', len(zcre.get(int(r['id']), [])),
                       len(zq.get(int(r['id']), []))],
            lambda r, d: d.update(creatures=zcre.get(int(r['id']), [])[:300], creaturesN=len(zcre.get(int(r['id']), [])),
                                  quests=zq.get(int(r['id']), [])[:300], challenges=zch.get(int(r['id']), []), events=zev.get(int(r['id']), [])))
    for t in ('pets', 'mounts', 'flairs'):
        generic(ctx, meta, t, f'select * from {t}', ['id', 'n', 'nd', 'i'],
                lambda r, t=t: [ctx.names[(t, int(r['id']))]['i']],
                lambda r, d, t=t: d.update(i=ctx.names[(t, int(r['id']))]['i'], spell=REF('spells', r['spell_id']), dd=ctx.de(r['description'])))
    # ---- housing ----
    generic(ctx, meta, 'decor', 'select * from housing_decors', ['id', 'n', 'nd', 'i', 'dtype', 'cur', 'cost'],
            lambda r: [ctx.names[('decor', int(r['id']))]['i'], clean(r['housing_decor_type_id']), clean(r['currency_id']), clean(r['cost'])],
            lambda r, d: d.update(i=ctx.names[('decor', int(r['id']))]['i'], item=IT(r['item_id']),
                                  dtype=dtypes.get(int(r['housing_decor_type_id'])) if r['housing_decor_type_id'] else None))

    def shots(r):
        sc = clean(r['screenshots'])
        return [ctx.icon(s) for s in sc if isinstance(s, str)] if isinstance(sc, list) else []

    def enh(r, d):
        d['dd'] = ctx.de(r['description'])
        d['shots'] = shots(r)
        d.pop('screenshots', None)
        cs = clean(r['costs'])
        if isinstance(cs, list):
            d['costs'] = [dict(c, item=ctx.ref('items', c.get('i'))) if c.get('t') == 2 else c for c in cs if isinstance(c, dict)]
        if r['parent_id']:
            d['parent'] = REF('enhancements', r['parent_id'])
    generic(ctx, meta, 'enhancements', 'select * from housing_enhancements', ['id', 'n', 'nd', 'i', 'etype'],
            lambda r: [(shots(r) or [None])[0], clean(r['etype'])], enh)
    generic(ctx, meta, 'skies', 'select * from housing_skies', ['id', 'n', 'nd', 'etype', 'cur', 'cost'],
            lambda r: [clean(r['etype']), clean(r['currency_id']), clean(r['cost'])], lambda r, d: None)

    # ---- search, meta, icon list ----
    srch = [[k[0], k[1], v['n'], v.get('nd'), v.get('i'), v.get('q'), ctx.fr(v['n'], v.get('nd'))] for k, v in ctx.names.items() if v.get('n')]
    dump(srch, os.path.join(a.out, 'search.json'))
    dump(meta, os.path.join(a.out, 'meta.json'))
    with open(os.path.join(a.out, '..', 'icons.json'), 'w') as f:
        json.dump(sorted(ctx.icons), f)
    print('icons referenced', len(ctx.icons), 'translations', len(ctx.tr))


if __name__ == '__main__':
    main()
