#!/usr/bin/env python3
"""Build the small index files the Datacube connector (mcp-worker/) reads from R2.

python3 build_mcp.py --site <site folder>        (reads <site>/data and <site>/objects, writes <site>/mcp)
python3 build_mcp.py --site <site folder> --part index     (only search shards and lists, ~1 min)
python3 build_mcp.py --site <site folder> --part details   (only mcp/d, ~2 min)

Why a separate index: a Cloudflare Worker on the free plan may use only ~10 ms CPU per request,
too little to parse search.json (16 MB) or a 800 KB detail bucket. So everything here is cut
into pieces of a few dozen KB that the Worker can load and parse quickly:

  mcp/s/<key>.json            search shards: every name word (en/de/fr) -> shard of its first 3 letters
  mcp/d/<type>/<n>.json       detail records, ~40 per file, lookup ids resolved; the map points (coords) are
                              kept as "locations" [[x, z], ...] with the zone map edges as "mapBounds"
  mcp/l/<type>/<group>.json   list rows for browsing, split by a group column (items: category, ...);
                              a big group is cut into level bands: <group>~<band>.json (band 50 = level 50-59)
  mcp/l/<type>/_groups.json   the groups of a type with names, counts and bands
  mcp/lookups.json            names for the numbers in list rows (slot, category, zone, ...)
  mcp/mounts.json             all mount items (copy of objects/mountitems.json)
  mcp/meta.json               types, record counts, shard counts, build time
"""
import argparse, collections, json, math, os, re, shutil, time, unicodedata

STOP = {'of', 'the', 'a', 'an', 'and', 'der', 'die', 'das', 'des', 'den', 'dem', 'von', 'und', 'ein', 'eine',
        'de', 'la', 'le', 'les', 'du', 'et', 'un', 'une', 'en', 'l', 'd'}
QUALITY = {1: 'Inferior', 2: 'Average', 3: 'Good', 4: 'Excellent', 5: 'Superb', 6: 'Legendary', 7: 'Artifact'}
FACTION = {'E': 'Exile', 'D': 'Dominion', 'B': 'Both'}
# list column -> meta.lookups table (shown as a name instead of the number)
LOOKUP_COLS = {'fam': 'item_families', 'cat': 'item_categories', 'typ': 'item_types', 'slot': 'item_slots',
               'zone': 'zones', 'path': 'player_paths', 'cls': 'player_classes', 'skill': 'tradeskills',
               'dtype': 'housing_decor_types', 'grp': 'achievement_groups', 'cur': 'currencies'}
# per-type exceptions to LOOKUP_COLS
LOOKUP_BY_TYPE = {'quests': {'cat': 'quest_categories', 'ep': 'quest_episodes'}, 'spells': {'cls': 'spell_classes'}}
# spell class ids (as CLASS_ID in web/src/lib/types.js)
SPELL_CLASSES = {1: 'Warrior', 2: 'Engineer', 3: 'Esper', 4: 'Spellslinger', 5: 'Stalker', 7: 'Medic', 14: 'Player',
                 36: 'Warrior', 37: 'Engineer', 38: 'Esper', 39: 'Medic', 40: 'Creature'}
# types whose list is split by a column (otherwise one file "all")
GROUP_BY = {'items': 'cat', 'creatures': 'zone', 'spells': 'cls', 'schematics': 'skill', 'achievements': 'grp'}
# detail fields left out (map drawing data, Jabbithole bookkeeping); coords and map become locations/mapBounds
DROP = {'mapPts', 'preview_data', 'material_cache', 'random_properties'}
# id fields of item details -> lookup table
ITEM_IDS = {'item_family_id': ('family', 'item_families'), 'item_category_id': ('category', 'item_categories'),
            'item_type_id': ('itemType', 'item_types'), 'item_slot_id': ('slot', 'item_slots')}
PER_FILE = 40
SHARD_MAX = 1500      # names per search shard before it is split
LIST_MAX = 1200       # rows per list file before a group is split by level (bands of 10)


def norm(s):
    """lower case, accents removed, only letters/digits and spaces (the Worker does the same)"""
    s = unicodedata.normalize('NFKD', (s or '').replace('ß', 'ss')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def key_of(word):
    return word[:3]


def locations(rec):
    """coords (Jabbithole sightings, [x, z] world units) -> locations without repeats; the zone map
    ([folder, west, north, east, south]) -> mapBounds, so a point can be placed on the zone map"""
    pts, m = rec.pop('coords', None), rec.pop('map', None)
    if pts:
        seen = set()
        rec['locations'] = [p for p in pts if tuple(p) not in seen and not seen.add(tuple(p))]
    if pts and m and len(m) == 5:
        rec['mapBounds'] = dict(zip(('west', 'north', 'east', 'south'), m[1:]))


def dump(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', required=True)
    ap.add_argument('--part', choices=('all', 'index', 'details'), default='all')
    a = ap.parse_args()
    idx, details = a.part in ('all', 'index'), a.part in ('all', 'details')
    data, out = os.path.join(a.site, 'data'), os.path.join(a.site, 'mcp')
    for sub in (('s', 'l') if idx else ()) + (('d',) if details else ()):
        if os.path.isdir(os.path.join(out, sub)):
            shutil.rmtree(os.path.join(out, sub))
    meta = json.load(open(os.path.join(data, 'meta.json'), encoding='utf-8'))
    lk = dict(meta['lookups'], spell_classes={str(k): {'n': v} for k, v in SPELL_CLASSES.items()})

    def name_of(table, v):
        e = lk.get(table, {}).get(str(v))
        if not e:
            return None
        return {k: e[k] for k in ('n', 'nd', 'nf') if e.get(k)}

    # ---- search shards ----
    # key = first 3 letters of a word; a key with too many names is split once more by the first 4 letters
    # (meta "split" lists those keys; a 3-letter query word of a split key finds only that exact word)
    by3 = collections.defaultdict(list)
    for t, i, n, nd, ic, q, nf in [] if not idx else json.load(open(os.path.join(data, 'search.json'), encoding='utf-8')):
        row = [t, i, n, nd, nf, q]
        words = {w for w in norm(' '.join(x for x in (n, nd, nf) if x)).split() if len(w) >= 2 and w not in STOP}
        for k in {w[:3] for w in words}:
            by3[k].append((row, [w for w in words if w[:3] == k]))
    split, nfiles, biggest = [], 0, 0
    for k, entries in by3.items():
        if len(entries) <= SHARD_MAX:
            groups = {k: [r for r, _ in entries]}
        else:
            split.append(k)
            groups = collections.defaultdict(list)
            for r, ws in entries:
                for k4 in {w[:4] if len(w) > 3 else k for w in ws}:
                    groups[k4].append(r)
        for gk, rows in groups.items():
            dump(rows, os.path.join(out, 's', gk + '.json'))
            nfiles += 1
            biggest = max(biggest, len(rows))
    print('search shards', nfiles, 'split keys', len(split), 'biggest', biggest, flush=True)

    # ---- details and lists ----
    info = {}
    for t, tm in meta['types'].items():
        n = tm['count']
        nb_out = max(1, math.ceil(n / PER_FILE))
        files = collections.defaultdict(dict)
        for b in (range(tm['buckets']) if details else []):
            p = os.path.join(data, t, f'{b}.json')
            if not os.path.exists(p):
                continue
            for sid, rec in json.load(open(p, encoding='utf-8')).items():
                rec = {k: v for k, v in rec.items() if k not in DROP}
                locations(rec)
                if t == 'items':
                    for f, (nk, table) in ITEM_IDS.items():
                        if f in rec and name_of(table, rec[f]):
                            rec[nk] = name_of(table, rec[f])
                    if isinstance(rec.get('quality'), int):
                        rec['qualityName'] = QUALITY.get(rec['quality'])
                    for at in rec.get('attrs', []):
                        nm = name_of('attributes', at.get('a'))
                        if nm:
                            at.update(nm)
                files[int(sid) % nb_out][sid] = rec
        for b, recs in files.items():
            dump(recs, os.path.join(out, 'd', t, f'{b}.json'))

        info[t] = {'count': n, 'files': nb_out, 'groupBy': GROUP_BY.get(t)}
        print(t, n, 'records', nb_out, 'detail files', flush=True)
        if not idx:
            continue
        lst = json.load(open(os.path.join(data, t, 'list.json'), encoding='utf-8'))
        cols = lst['cols']
        gcol = GROUP_BY.get(t)
        lvcol = next((c for c in ('lvl', 'lmin', 'tier') if c in cols), None)
        groups = collections.defaultdict(list)
        for r in lst['rows']:
            o = {'id': r[0]}
            for c, v in zip(cols[1:], r[1:]):
                if v in (None, '', False) or c == 'i':
                    continue
                o[c] = FACTION.get(v, v) if c == 'fac' else v
            gv = r[cols.index(gcol)] if gcol else 'all'
            groups[str(gv) if gv is not None else 'none'].append(o)
        glist = []
        for g, rows in groups.items():
            e = {'group': g, 'count': len(rows)}
            if gcol and g != 'none':
                e.update(name_of({**LOOKUP_COLS, **LOOKUP_BY_TYPE.get(t, {})}[gcol], g) or {})
            if len(rows) > LIST_MAX and lvcol:
                bands = collections.defaultdict(list)
                for o in rows:
                    lv = o.get(lvcol)
                    bands[int(lv) // 10 * 10 if isinstance(lv, (int, float)) else -1].append(o)
                e['bands'] = {}
                for b, br in sorted(bands.items()):
                    dump(br, os.path.join(out, 'l', t, f'{g}~{b}.json'))
                    e['bands'][str(b)] = len(br)
            else:
                dump(rows, os.path.join(out, 'l', t, g + '.json'))
            glist.append(e)
        glist.sort(key=lambda e: -e['count'])
        dump({'groupBy': gcol, 'levelCol': lvcol, 'cols': cols, 'groups': glist}, os.path.join(out, 'l', t, '_groups.json'))
        print('   ', len(groups), 'list groups', flush=True)

    if not idx:
        print('done ->', out)
        return
    mi = os.path.join(a.site, 'objects', 'mountitems.json')
    if os.path.exists(mi):
        shutil.copy(mi, os.path.join(out, 'mounts.json'))
    dump({'types': info, 'built': time.strftime('%Y-%m-%d %H:%M'), 'perFile': PER_FILE, 'split': sorted(split)},
         os.path.join(out, 'meta.json'))
    # names for the numbers in list rows (attributes are already resolved in item details)
    dump({k: v for k, v in lk.items() if k != 'attributes'}, os.path.join(out, 'lookups.json'))
    print('done ->', out)


if __name__ == '__main__':
    main()
