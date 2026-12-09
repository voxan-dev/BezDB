#!/usr/bin/env python3
"""Add entries that exist only in the game client to the Jabbithole SQLite file.

python3 client_supplement.py --db jabbithole.sqlite --client-json DB-json --en en-US.bin --de de-DE.bin

Jabbithole only knows what its players saw (game versions up to 7). The client lists more quests,
achievements, titles, challenges, public events, path missions and datacubes. This script inserts the named
ones into the Jabbithole tables, in the same shape, so build_data.py treats them like the rest. They get the
id OFFSET + client id (so they never collide with Jabbithole ids), keep the client id as game_id and carry
client_only = 't'. Locations, drops and quest givers are not in the client, so those stay empty.

Running it again first removes the rows it added before.
"""
import argparse, collections, json, os, re, sqlite3, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wslang, wsmacro  # noqa: E402

OFFSET = 100000
MAIN = ('quests', 'achievements', 'titles', 'challenges', 'public_events', 'path_missions', 'datacubes')
CHILD = ('quest_objectives', 'quest_zones', 'quest_reward_items', 'achievement_titles', 'public_event_zones',
         'public_event_objectives', 'path_episode_missions')
# names of internal or test entries
JUNK = re.compile(r'\b(TEST|Test|test|DEPRECATED|Deprecated|UNUSED|Unused|DNT|PH|TBD|TEMP|OLD|CUT|NYI|ARCHIVE)\b|DO NOT USE|PLACEHOLDER|'
                  r'[Pp]lace ?[Hh]older|\b[a-z]{0,3}test\d*\b|DEPRECAT|^\s*\[(DEV|PH|TEST|OLD|CUT|UNUSED|NYI|TBD|WIP)|'
                  r'^\s*[\[(]?(zz|ZZ|xx|XX)|^\s*[a-z]|^[A-Z]{1,4}\d{1,3}[a-z]?\s*[-:]|^[A-Z]{2,5}( [A-Z]{1,5})* - |'
                  r'^[^a-z]{8,}$|[<>$@#\\]|^\W*\d*\W*$')


def table(client, name):
    path = os.path.join(client, name + '.json')
    if not os.path.exists(path):
        return {}
    return {r['ID']: r for r in next(iter(json.load(open(path, encoding='utf-8')).values()))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--db', required=True)
    ap.add_argument('--client-json', required=True)
    ap.add_argument('--en', required=True)
    ap.add_argument('--de', required=True)
    a = ap.parse_args()
    en, de = wslang.read(a.en), wslang.read(a.de)
    mac = wsmacro.Macros(a.client_json)
    db = sqlite3.connect(a.db)
    db.row_factory = sqlite3.Row
    T = lambda n: table(a.client_json, n)  # noqa: E731

    def txt(i):
        """English text of a text id with its macros filled in (None if empty or a macro cannot be filled)."""
        t = en.get(i) if i else None
        if not t or not t.strip():
            return None
        t = wsmacro.PLURAL.sub('', t) if '{p:' in t and '$' not in t else t
        return mac.resolve(t, en, 'en') if '$' in t else t.strip()

    def real(i):
        """A shown name: English and German text, no test or internal markers."""
        n = txt(i)
        return n if n and de.get(i) and not JUNK.search(n) else None

    # ---- columns, cleanup ----
    for t in MAIN + CHILD:
        cols = [r[1] for r in db.execute(f'pragma table_info({t})')]
        if 'client_only' not in cols:
            db.execute(f'alter table {t} add column client_only text')
        db.execute(f"delete from {t} where client_only = 't'")
    cols = {t: {r[1] for r in db.execute(f'pragma table_info({t})')} for t in MAIN + CHILD}
    nid = collections.Counter()

    def ins(t, **v):
        if t in CHILD:
            nid[t] += 1
            v['id'] = 10_000_000 + nid[t]
        v.update(client_only='t', enabled='t')
        v = {k: (None if x is None else str(x)) for k, x in v.items() if k in cols[t]}
        db.execute(f'insert into {t} ({",".join(chr(34) + k + chr(34) for k in v)}) values ({",".join("?" * len(v))})', list(v.values()))

    def known(t):
        return {int(r[0]) for r in db.execute(f'select game_id from {t} where game_id is not null')}

    def gmap(t):
        return {int(r[1]): r[0] for r in db.execute(f'select id, game_id from {t} where game_id is not null')}

    def fac(d, ex, do):
        d['is_exile'], d['is_dominion'] = ('t' if ex else 'f'), ('t' if do else 'f')
        return d

    # ---- world zone -> Jabbithole zone, by majority over entries both sides know ----
    votes = collections.defaultdict(collections.Counter)
    Q, C, P = T('Quest2'), T('Challenge'), T('PublicEvent')
    for sql, src in (('select q.game_id, z.zone_id from quests q join quest_zones z on z.quest_id = q.id', Q),
                     ('select game_id, zone_id from challenges', C), ('select game_id, real_zone_id from public_events', P)):
        for g, z in db.execute(sql):
            c = src.get(int(g)) if g else None
            if c and z and c.get('worldZoneId'):
                votes[c['worldZoneId']][z] += 1
    zone = {}
    for w, c in votes.items():
        z, n = c.most_common(1)[0]
        if n >= 2 and n >= .6 * sum(c.values()):
            zone[w] = z
    print('world zones mapped', len(zone), flush=True)
    items = gmap('items')
    added = collections.Counter()

    # ---- quests ----
    O, qcat = T('QuestObjective'), gmap('quest_categories')
    rew = collections.defaultdict(list)
    for r in T('Quest2Reward').values():
        rew[r['quest2Id']].append(r)
    have = known('quests')
    for i, c in Q.items():
        n = real(c['localizedTextIdTitle'])
        if i in have or not n:
            continue
        qid = OFFSET + i
        e = c['questPlayerFactionEnum']
        ins('quests', **fac(dict(id=qid, game_id=i, name=n, summary=txt(c['localizedTextIdText']), level=c['conLevel'],
                                 min_level=c['preq_level'], difficulty=c['quest2DifficultyId'], quest_type=c['type'],
                                 quest_category_id=qcat.get(c['questCategoryId'])), e in (0, 2), e in (1, 2)))
        if zone.get(c['worldZoneId']):
            ins('quest_zones', quest_id=qid, zone_id=zone[c['worldZoneId']])
        k = 0
        for f in ('objective0', 'objective01', 'objective02', 'objective03', 'objective04', 'objective05'):
            o = O.get(c[f])
            t = o and (txt(o['localizedTextIdFull']) or txt(o['localizedTextIdShort']))
            if t:
                ins('quest_objectives', quest_id=qid, order=k, text=t)
                k += 1
        for r in rew.get(i, []):
            if r['quest2RewardTypeId'] == 1 and r['objectId'] in items:
                ins('quest_reward_items', quest_id=qid, item_id=items[r['objectId']], amount=r['objectAmount'], game_id_item=r['objectId'])
        added['quests'] += 1

    # ---- titles (Jabbithole has no game id here: matched by English name) ----
    CT, CTC = T('CharacterTitle'), T('CharacterTitleCategory')
    jt = {r[1].strip().lower(): r[0] for r in db.execute('select id, name from titles')}
    title_id = {}
    for i, c in CT.items():
        # localizedTextIdTitle is the bare title ("Blade-Wind"), localizedTextIdName the format with $(self.name)
        n, fmt = real(c['localizedTextIdTitle']), en.get(c['localizedTextIdName'])
        if not n:
            continue
        fmt = fmt.replace('$(self.name)', '<name>') if fmt and '$(self.name)' in fmt and '$?' not in fmt else None
        if n.strip().lower() in jt:
            title_id[i] = jt[n.strip().lower()]
            continue
        cat = CTC.get(c['characterTitleCategoryId'])
        if cat and 'test' in (en.get(cat['localizedTextId']) or 'test').lower():
            continue
        ins('titles', **fac(dict(id=OFFSET + i, name=n, format=fmt, group=cat and txt(cat['localizedTextId'])), True, True))
        title_id[i] = OFFSET + i
        added['titles'] += 1

    # ---- achievements ----
    A, agrp, have = T('Achievement'), gmap('achievement_groups'), known('achievements')
    for i, c in A.items():
        n = real(c['localizedTextIdTitle'])
        if i in have or not n:
            continue
        ins('achievements', id=OFFSET + i, game_id=i, name=n, description=txt(c['localizedTextIdProgress']),
            description_done=txt(c['localizedTextIdDesc']), achievement_group_id=agrp.get(c['achievementCategoryId']),
            points={1: 10, 2: 25, 3: 50}.get(c['achievementPointEnum'], 0), is_guild='t' if c['flags'] & 4 else 'f')
        if title_id.get(c['characterTitleId']):
            ins('achievement_titles', achievement_id=OFFSET + i, title_id=title_id[c['characterTitleId']])
        added['achievements'] += 1

    # ---- challenges ----
    have = known('challenges')
    for i, c in C.items():
        n = real(c['localizedTextIdName'])
        if i in have or not n:
            continue
        ins('challenges', id=OFFSET + i, game_id=i, name=n, description=txt(c['localizedTextIdProgress']),
            zone_id=zone.get(c['worldZoneId']), challenge_type=c['challengeTypeEnum'])
        added['challenges'] += 1

    # ---- public events ----
    PO = collections.defaultdict(list)
    for o in T('PublicEventObjective').values():
        PO[o['publicEventId']].append(o)
    have = known('public_events')
    for i, c in P.items():
        n = real(c['localizedTextIdName'])
        if i in have or not n:
            continue
        z = zone.get(c['worldZoneId'])
        ins('public_events', id=OFFSET + i, game_id=i, name=n, real_zone_id=z, event_type=c['publicEventTypeEnum'])
        if z:
            ins('public_event_zones', public_event_id=OFFSET + i, zone_id=z)
        for o in sorted(PO.get(i, []), key=lambda o: (o['displayOrder'], o['ID'])):
            t = txt(o['localizedTextId'])
            if t:
                ins('public_event_objectives', public_event_id=OFFSET + i, text=t, objective_type=o['publicEventObjectiveTypeEnum'], game_id=o['ID'])
        added['public_events'] += 1

    # ---- path missions ----
    M, eps, have = T('PathMission'), gmap('path_episodes'), known('path_missions')
    for i, c in M.items():
        n = real(c['localizedTextIdName'])
        if i in have or not n:
            continue
        e = c['pathMissionFactionEnum']
        ins('path_missions', **fac(dict(id=OFFSET + i, game_id=i, name=n, summary_text=txt(c['localizedTextIdSummary']),
                                        unlock_text=txt(c['localizedTextIdUnlock']), mission_type=c['pathMissionTypeEnum'],
                                        player_path_id={0: 1, 1: 2, 2: 4, 3: 3}.get(c['pathTypeEnum'])), e in (0, 1), e in (0, 2)))
        if eps.get(c['pathEpisodeId']):
            ins('path_episode_missions', path_episode_id=eps[c['pathEpisodeId']], path_mission_id=OFFSET + i)
        added['path_missions'] += 1

    # ---- datacubes ----
    vol = {}
    for v in T('DatacubeVolume').values():
        for k in range(16):
            d = v.get(f'datacubeId{k:02d}')
            if d:
                vol[d] = txt(v['localizedTextIdName'])
    have = known('datacubes')
    for i, c in T('Datacube').items():
        n = real(c['localizedTextIdTitle'])
        if i in have or not n:
            continue
        body = '\n\n'.join(t for t in (txt(c[f'localizedTextIdText{k:02d}']) for k in range(6)) if t)
        ins('datacubes', id=OFFSET + i, game_id=i, name=n, description=body or None, datacube_type=c['datacubeTypeEnum'],
            volume_name=vol.get(i))
        added['datacubes'] += 1

    db.commit()
    print('client-only entries added:', dict(added), flush=True)


if __name__ == '__main__':
    main()
