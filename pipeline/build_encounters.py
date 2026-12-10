#!/usr/bin/env python3
"""Bezgelor's boss fights for the creature pages ("Bezgelor-Kampfübersicht").

Reads the encounter scripts of a bezgelor checkout (the `script` blocks in
apps/bezgelor_data/priv/data/instances/*.json: phases, abilities with first_ms/every_ms, hazards, tuning,
enrage, extra) together with the research lists of the same files (encounters[].abilities[] with telegraphs),
and writes what the page needs:

  data/encounters/index.json   {English creature name, lower case: [[instance slug, encounter id], ...]}
  data/encounters/<slug>.json  {slug, n, encounters: {id: {...}}}
  data/encounters/instances.json  dungeons, adventures, shiphands and raids with their bosses and the lore
                                  (datacubes found in the instance's zones), for the #/dungeons ... pages

This is how the private server runs the fight, not the original game. Spells and creatures become references to
their Datacube pages (Spell4 ID -> Jabbithole spells.game_id; Creature2 name -> Jabbithole creature name), with
their names in English/German/French from the client. Without --jh/--client-json the files are still written,
with the names from the bezgelor data and without links (for a quick test).

python3 build_encounters.py --bezgelor <checkout> --data out/data [--jh jabbithole.sqlite --client-json DB-json
                            --en en-US.bin --de de-DE.bin [--fr fr-FR.bin]]
"""
import argparse, collections, glob, json, os, re, sqlite3, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wslang  # noqa: E402

DIFFS = ('normal', 'veteran')


def rows(client, name):
    path = os.path.join(client, name + '.json')
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as fh:
        d = json.load(fh)
    return {r['ID']: r for r in (d if isinstance(d, list) else next(iter(d.values())))}


URL = re.compile(r'https?://\S+')
FILE = re.compile(r'[\w./-]+\.(?:ex|exs|json|lua|md|py|txt)\b')


def clean_text(s):
    """A research note without sources: no links, no file names (they mean nothing on the page)."""
    if not s:
        return None
    s = re.sub(r'\s*\([^()]*(?:https?://|\.(?:ex|json|lua|md|py)\b)[^()]*\)', '', s)
    s = re.sub(r'\s*\(\d+(?:\s*[,/]\s*\d+)*\)', '', s)  # bare IDs
    s = URL.sub('', s)
    parts = [p for p in re.split(r'(?<=[.;])\s+', s) if not FILE.search(p)]
    s = re.sub(r'\s+', ' ', ' '.join(parts)).strip(' ;,')
    s = re.sub(r'\s+([.,;])', r'\1', s)
    return s or None


class Names:
    def __init__(s, a):
        s.ok = bool(a.jh and a.client_json and a.en and a.de)
        s.spell_page, s.creature_pages = {}, collections.defaultdict(list)
        s.langs = {}
        s.fallback = {}  # Spell4 ID -> English name from the research lists (used when the client is not given)
        if not s.ok:
            return
        db = sqlite3.connect(a.jh)
        for jid, gid in db.execute('select id, game_id from spells where game_id is not null'):
            try:
                s.spell_page.setdefault(int(gid), int(jid))
            except (TypeError, ValueError):
                pass
        for jid, name in db.execute('select id, name from creatures where name is not null'):
            s.creature_pages[name.strip().lower()].append(int(jid))
        s.langs = {'n': wslang.read(a.en), 'nd': wslang.read(a.de)}
        if a.fr and os.path.exists(a.fr):
            s.langs['nf'] = wslang.read(a.fr)
        s.datacube_page = {}
        for jid, gid in db.execute('select id, game_id from datacubes where game_id is not null'):
            try:
                s.datacube_page.setdefault(int(gid), int(jid))
            except (TypeError, ValueError):
                pass
        s.datacubes = rows(a.client_json, 'Datacube')
        s.mgm = rows(a.client_json, 'MatchingGameMap')
        s.wz = rows(a.client_json, 'WorldZone')
        s.spell4 = rows(a.client_json, 'Spell4')
        s.base = rows(a.client_json, 'Spell4Base')
        s.c2 = rows(a.client_json, 'Creature2')
        print(f'  names: {len(s.spell_page)} spell pages, {len(s.creature_pages)} creature names, {len(s.spell4)} Spell4, {len(s.c2)} Creature2', flush=True)

    def texts(s, tid):
        return {k: v.get(tid) for k, v in s.langs.items() if v.get(tid)}

    def spell(s, sid, fallback=None):
        """{t, id?, n, nd, nf, g} for a Spell4 ID; id only when Datacube has a page for it."""
        try:
            sid = int(sid)
        except (TypeError, ValueError):
            return None
        r = {'t': 'spells', 'g': sid}
        if s.ok:
            sp = s.spell4.get(sid) or {}
            b = s.base.get(sp.get('spell4BaseIdBaseSpell')) or {}
            r.update(s.texts(b.get('localizedTextIdName')))
            if sid in s.spell_page:
                r['id'] = s.spell_page[sid]
        r.setdefault('n', s.fallback.get(sid) or fallback or '')
        return r

    def creature_name(s, cid):
        c = s.c2.get(int(cid)) if s.ok else None
        return s.texts(c.get('localizedTextIdName')) if c else {}

    def creature(s, cid, fallback=None):
        """{t, n, nd, nf, ids?} for a Creature2 ID; ids = Datacube pages of the same English name."""
        try:
            cid = int(cid)
        except (TypeError, ValueError):
            return None
        r = {'t': 'creatures', 'g': cid, **s.creature_name(cid)}
        r.setdefault('n', fallback or '')
        pages = s.creature_pages.get((r['n'] or '').strip().lower()) if r['n'] else None
        if pages:
            r['id'] = pages[0]
        return r


def instance_names(names, inst):
    """the instance's name in all languages: a MatchingGameMap or WorldZone row of the instance whose English
    name is the research name"""
    out = {'n': inst.get('name') or inst['slug']}
    if not names.ok:
        return out
    want = out['n'].strip().lower()
    for table, ids in ((names.mgm, inst.get('matching_game_map_ids') or []), (names.wz, inst.get('zone_ids') or [])):
        for i in ids:
            r = table.get(i) or {}
            for k, v in r.items():
                if k.startswith('localizedTextId') and isinstance(v, int) and v:
                    t = names.texts(v)
                    if (t.get('n') or '').strip().lower() == want:
                        return {**out, **t}
    return out


def lore(names, inst):
    """datacubes, tales and journal entries the client places in the instance's zones"""
    # only the instance's own zones (WorldZone flag 0x10): adventures also list the open-world zone around them,
    # whose datacubes are not theirs
    zones = {z for z in inst.get('zone_ids') or [] if z and (names.wz.get(z) or {}).get('flags', 0) & 0x10} if names.ok else set()
    if not zones:
        return []
    out = []
    for i, c in sorted(names.datacubes.items()):
        if c.get('worldZoneId') not in zones:
            continue
        t = names.texts(c.get('localizedTextIdTitle'))
        if not t.get('n'):
            continue
        r = {'t': 'datacubes', **t, 'k': c.get('datacubeTypeEnum')}
        if i in names.datacube_page:
            r['id'] = names.datacube_page[i]
        body = {k: names.texts(c.get(f'localizedTextIdText{j:02d}')).get(k) for k in names.langs for j in (0,)}
        for k, v in body.items():
            if v:
                v = re.sub(r'<[^>]+>', '', v.replace('\\n', '\n')).strip()
                r['x' + k[1:]] = v[:420] + ('…' if len(v) > 420 else '')
        out.append(r)
    return out


def description(names, inst):
    """the official blurb of the instance (MatchingGameMap description) without its leading facts
    (minimum level, players, faction only), in all languages"""
    if not names.ok:
        return {}
    for i in inst.get('matching_game_map_ids') or []:
        t = names.texts((names.mgm.get(i) or {}).get('localizedTextIdDescription'))
        if not t:
            continue
        out = {}
        for k, v in t.items():
            v = re.sub(r'<[^>]+>', '', v.replace('\\n', '\n')).strip()
            paras = [x.strip() for x in re.split(r'\n\s*\n|\n', v) if x.strip()]
            while paras and len(paras[0]) < 45:
                paras.pop(0)
            if paras:
                out['d' + k[1:]] = '\n\n'.join(paras)
        if out:
            return out
    return {}


KINDS = ('dungeon', 'adventure', 'expedition', 'raid')


def per_diff(v, f):
    """apply f to a plain value or to each value of a {normal, veteran} map"""
    if isinstance(v, dict) and set(v) <= set(DIFFS):
        return {k: f(x) for k, x in v.items()}
    return f(v)


def spell_list(names, v):
    if v is True or v is False or v is None:
        return v
    if isinstance(v, (int, str)):
        v = [v]
    return [names.spell(x) for x in v if names.spell(x)]


def action(names, a):
    """one script action, with spells and creatures as references and without coordinates"""
    if not isinstance(a, dict):
        return None
    if set(a) <= set(DIFFS):
        return {k: action(names, x) for k, x in a.items()}
    o = {}
    for k, v in a.items():
        if k in ('at', 'to', 'data', 'basis', 'tag'):
            continue
        if k == 'spawn':
            o['spawn'] = per_diff(v, lambda x: names.creature(x))
        elif k == 'cast':
            o['cast'] = per_diff(v, lambda x: names.spell(x))
        else:
            o[k] = v
    return o


def actions(names, lst):
    out = [action(names, a) for a in (lst or [])]
    # map signals and flag toggles are plumbing, not something a player sees
    return [a for a in out if a and not ('signal' in a or set(a) == {'flags'})]


def telegraphs(research, sid, seen=None):
    """telegraphs of a Spell4 from the research list, following its proxies one level"""
    seen = seen or set()
    if sid in seen or sid not in research:
        return []
    seen.add(sid)
    r = research[sid]
    out = [dict(sh=t.get('shape'), p=t.get('params'), o=t.get('offset_xz') or t.get('offset'), r=t.get('rotation'))
           for t in r.get('telegraphs') or []]
    if not out:
        for p in r.get('proxies_spell4_ids') or []:
            out += telegraphs(research, p, seen)
    return out


def encounter(names, inst, e):
    s = e['script']
    enc = s.get('encounter') or {}
    research = {}
    for ab in e.get('abilities') or []:
        if ab.get('spell4_id'):
            research.setdefault(int(ab['spell4_id']), ab)
    cid = e.get('creature_id')
    cids = cid if isinstance(cid, dict) else {'normal': cid} if cid else {}
    lvl = inst.get('level') or {}
    tuning = enc.get('tuning') or {}
    o = {
        'id': e['id'],
        'n': re.sub(r'\s*\(.*?\)\s*$', '', e.get('name') or e['id']),
        'role': e.get('role'),
        'lvl': {k: lvl.get(f'{k}_creature_level') for k in DIFFS if lvl.get(f'{k}_creature_level')},
        'mod': bool(s.get('module')),
        'boss': {k: names.creature(v, e.get('name')) for k, v in cids.items() if v},
        'hp': {k: (tuning.get(k) or {}).get('health') for k in DIFFS if (tuning.get(k) or {}).get('health')},
        'dmg': {k: (tuning.get(k) or {}).get('damage_scale') for k in DIFFS if (tuning.get(k) or {}).get('damage_scale') is not None},
        'prov': s.get('basis', '').split(' ', 1)[0] if s.get('basis') else None,
    }
    for k in ('leash_range', 'stationary', 'interrupt_armor', 'aggro_range'):
        if k in enc:
            o[k] = enc[k]
    if 'auto_attack' in enc:
        o['aa'] = per_diff(enc['auto_attack'], lambda v: spell_list(names, v))
    if enc.get('passives'):
        o['passives'] = spell_list(names, enc['passives'])
    if enc.get('moo_spell'):
        o['moo'] = names.spell(enc['moo_spell'])
    note = clean_text(e.get('notes'))
    if note:
        o['notes'] = note
    en = enc.get('enrage')
    if en:
        o['enrage'] = {'ms': en.get('after_ms'), 'act': actions(names, en.get('actions')), 'prov': en.get('provenance')}
    o['phases'] = []
    for p in enc.get('phases') or []:
        o['phases'].append({k: v for k, v in {
            'id': p.get('id'), 'hb': p.get('health_below'), 'diff': p.get('difficulty'),
            'enter': actions(names, p.get('on_enter')),
            'after': next(({'ms': a['set_phase_after'], 'to': a.get('phase')} for a in p.get('on_enter') or []
                           if isinstance(a, dict) and 'set_phase_after' in a), None),
            'prov': p.get('provenance')}.items() if v not in (None, [])})
    o['abilities'] = []
    for a in enc.get('abilities') or []:
        sid = a.get('spell4_id')
        x = {
            's': per_diff(sid, lambda v: names.spell(v, a.get('name'))),
            'n': a.get('name'),
            'first': a.get('first_ms'), 'every': a.get('every_ms'), 'jit': a.get('jitter_ms'),
            'tgt': a.get('target'), 'ph': a.get('phases'), 'diff': a.get('difficulty'),
            'burst': a.get('burst'), 'wc': a.get('while_casting'),
            'act': actions(names, a.get('actions')), 'prov': a.get('provenance'),
        }
        if a.get('veteran_spell4_id'):
            x['vs'] = names.spell(a['veteran_spell4_id'], a.get('name'))
        h = a.get('hazard')
        if h:
            x['hz'] = {'ms': h.get('linger_ms'), 'u': names.creature(h['creature']) if h.get('creature') else None}
        first_sid = sid if not isinstance(sid, dict) else sid.get('normal')
        info = research.get(int(first_sid)) if first_sid else None
        if info:
            x['cast'] = info.get('cast_ms') or None
            x['chan'] = info.get('channel_max_ms') or None
            rg = info.get('range')
            rg = rg[-1] if isinstance(rg, list) and rg else rg
            if isinstance(rg, (int, float)) and rg:
                x['range'] = rg
        tel = telegraphs(research, int(first_sid)) if first_sid else []
        if tel:
            x['tel'] = tel
        o['abilities'].append({k: v for k, v in x.items() if v not in (None, [], False)})
    cyc = (enc.get('extra') or {}).get('cycle')
    if cyc:
        o['cycle'] = {
            'armor': cyc.get('armor'), 'first': cyc.get('first_ms'), 'repeat': cyc.get('repeat_ms'), 'gap': cyc.get('gap_ms'),
            'retry': cyc.get('retry_ms'), 'fail': cyc.get('fail_share'),
            'later': cyc.get('later'),
            'v': {k: {'s': per_diff(v.get('spell'), lambda x: names.spell(x)), 'cast': v.get('cast_ms'),
                      'push': bool(v.get('pushback')), 'hold': (v.get('hold') or {}).get('kind'),
                      'aura': names.spell(v['hold']['aura']) if (v.get('hold') or {}).get('aura') else None}
                  for k, v in (cyc.get('variants') or {}).items()},
        }
    return {k: v for k, v in o.items() if v not in (None, {}, [])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bezgelor', required=True, help='a bezgelor checkout (the branch the server runs)')
    ap.add_argument('--data', required=True, help='the data folder of the site (out/data)')
    ap.add_argument('--jh', help='jabbithole.sqlite, for the links to spell and creature pages')
    ap.add_argument('--client-json', help='client tables as JSON, for spell and creature names')
    ap.add_argument('--en')
    ap.add_argument('--de')
    ap.add_argument('--fr')
    a = ap.parse_args()
    names = Names(a)
    out = os.path.join(a.data, 'encounters')
    os.makedirs(out, exist_ok=True)
    index = collections.defaultdict(list)
    catalog = []
    count = mods = 0
    files = sorted(glob.glob(os.path.join(a.bezgelor, 'apps', 'bezgelor_data', 'priv', 'data', 'instances', '*.json')))
    for f in files:
        with open(f, encoding='utf-8') as fh:
            for e in json.load(fh).get('encounters') or []:
                for ab in e.get('abilities') or []:
                    if ab.get('spell4_id') and ab.get('name'):
                        names.fallback.setdefault(int(ab['spell4_id']), ab['name'])
    for f in files:
        with open(f, encoding='utf-8') as fh:
            inst = json.load(fh)
        encs = {}
        for e in inst.get('encounters') or []:
            if not (e.get('script') or {}).get('encounter'):
                continue
            x = encounter(names, inst, e)
            encs[e['id']] = x
            count += 1
            mods += x.get('mod', False)
            # the creature page finds its fight by its English name (Jabbithole creatures have no Creature2 ID)
            keys = {b['n'].strip().lower() for b in x.get('boss', {}).values() if b and b.get('n')}
            keys.add(x['n'].strip().lower())
            for k in sorted(keys):
                if [inst['slug'], e['id']] not in index[k]:
                    index[k].append([inst['slug'], e['id']])
        if inst.get('kind') in KINDS:
            lvl = inst.get('level') or {}
            gs = inst.get('group_size')
            bosses = []
            for e in inst.get('encounters') or []:
                nm_ = re.sub(r'\s*\(.*?\)\s*$', '', e.get('name') or e['id'])
                cids = e.get('creature_id')
                cids = cids if isinstance(cids, dict) else {'normal': cids} if cids else {}
                ref = next((names.creature(v, nm_) for v in cids.values() if v), None) or {'t': 'creatures', 'n': nm_}
                if not ref.get('id') and names.creature_pages.get(nm_.strip().lower()):
                    ref['id'] = names.creature_pages[nm_.strip().lower()][0]
                bosses.append({k: v for k, v in {'e': e['id'], 'role': e.get('role'), 'ref': ref, 'fight': e['id'] in encs,
                                                 'opt': '(optional' in (e.get('name') or '')}.items() if v not in (None, False)})
            catalog.append({k: v for k, v in {
                'slug': inst['slug'], 'kind': inst['kind'], **instance_names(names, inst),
                'lvl': lvl.get('normal_creature_level') or lvl.get('queue_min'), 'vlvl': lvl.get('veteran_creature_level'),
                'size': gs.get('max') if isinstance(gs, dict) else gs, 'vet': 'veteran' in (inst.get('difficulties') or {}),
                'min': inst.get('expected_completion_minutes'),
                **description(names, inst), 'bosses': bosses, 'lore': lore(names, inst)[:60]}.items() if v not in (None, [], False)})
        if encs:
            doc = {'slug': inst['slug'], 'n': inst.get('name'), 'kind': inst.get('kind'), 'encounters': encs}
            with open(os.path.join(out, inst['slug'] + '.json'), 'w', encoding='utf-8') as fh:
                json.dump(doc, fh, ensure_ascii=False, separators=(',', ':'))
    catalog.sort(key=lambda x: (KINDS.index(x['kind']), x.get('lvl') or 0, x['n']))
    with open(os.path.join(out, 'instances.json'), 'w', encoding='utf-8') as fh:
        json.dump(catalog, fh, ensure_ascii=False, separators=(',', ':'))
    print(f'  instances: {len(catalog)}, {sum(len(x.get("lore", [])) for x in catalog)} lore entries', flush=True)
    with open(os.path.join(out, 'index.json'), 'w', encoding='utf-8') as fh:
        json.dump(index, fh, separators=(',', ':'))
    print(f'  encounters: {count} ({mods} with their own server code), {len(index)} creature names', flush=True)


if __name__ == '__main__':
    main()
