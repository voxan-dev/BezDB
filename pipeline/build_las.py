#!/usr/bin/env python3
"""Data for the LAS and AMP planner (#/las).

python3 build_las.py --client-json DB-json --en en-US.bin --de de-DE.bin [--fr fr-FR.bin] --data out/data [--icons out/icons.json]

Writes out/data/las.json: per class its abilities (SpellLevel: the level each is learnt at; tiers from Spell4 rows of the
same Spell4Base with abilityPointCost and the level Spell4TierRequirements asks), its AMPs (EldanAugmentation, classId
0 = every class) and the AMP categories, plus the point rules. The rules follow Bezgelor
(apps/bezgelor_data/lib/bezgelor_data/abilities.ex and amps.ex):

    tier points  = XpPerLevel.abilityPointsPerLevel summed up to the level
    AMP power    = GameFormula 942: from dataint0 (level 10) dataint01 + (level - dataint0) * datafloat0
    LAS slots    = 8 ability slots, open at the levels 1, 1, 1, 4, 5, 7, 9, 10 (ActionSlotPrereq)
    AMP tiers    = a category's tier 2 opens at tier2CostAmount00 power spent on its tier 1, tier 3 at tier3CostAmount00
                   spent on tiers 1 and 2; an AMP needs its eldanAugmentationIdRequired

With --icons the ability icon names are added to icons.json, so build_icons.py converts them too.
"""
import argparse, json, math, os, re, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wslang  # noqa: E402

MACRO = re.compile(r'\$\((spell|eff)=(\d+)(?:\.([\w.]+))?\)')
SLOT_LEVELS = [1, 1, 1, 4, 5, 7, 9, 10]


def rows(client, name):
    p = os.path.join(client, name + '.json')
    if not os.path.exists(p):
        return []
    d = json.load(open(p, encoding='utf-8'))
    return d if isinstance(d, list) else next(iter(d.values()))


def f32(bits):
    v = struct.unpack('<f', struct.pack('<I', int(bits or 0) & 0xFFFFFFFF))[0]
    return 0.0 if (math.isnan(v) or math.isinf(v)) else v


def r4(v):
    v = round(float(v), 4)
    return int(v) if v == int(v) else v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--client-json', required=True)
    ap.add_argument('--en', required=True)
    ap.add_argument('--de', required=True)
    ap.add_argument('--fr')
    ap.add_argument('--data', required=True)
    ap.add_argument('--icons', help='icons.json to add the ability icon names to')
    a = ap.parse_args()
    c = a.client_json
    langs = {'en': wslang.read(a.en), 'de': wslang.read(a.de)}
    if a.fr and os.path.exists(a.fr):
        langs['fr'] = wslang.read(a.fr)
    keys = {'en': 'n', 'de': 'nd', 'fr': 'nf'}

    s4 = {r['ID']: r for r in rows(c, 'Spell4')}
    sb = {r['ID']: r for r in rows(c, 'Spell4Base')}
    tiers_of = {}
    for r in s4.values():
        tiers_of.setdefault(r['spell4BaseIdBaseSpell'], []).append(r)
    tier_level = {r['tierIndex']: r['levelRequirement'] for r in rows(c, 'Spell4TierRequirements')}

    # texts with $(spell=..) and $(eff=..) macros: effects are looked up only for the texts we keep
    texts = []

    def collect(tid):
        if tid:
            texts.append(tid)
        return tid

    def clean(s):
        return re.sub(r'\{p:[^}]*\}', '', s).replace('\\n', '\n').strip() if s else s

    def name(tid, suffix=''):
        o = {}
        for lang, t in langs.items():
            v = clean(t.get(tid)) if tid else None
            if v:
                o[keys[lang] + suffix] = v
        return o

    icons = set()

    def icon(n):
        if not n:
            return None
        n = n.lower().split(':')[-1]
        icons.add(n)
        return n

    classes = {r['ID']: r for r in rows(c, 'Class')}
    out_classes = {}
    for cid in classes:
        seen = set()
        abilities = []
        for r in sorted((r for r in rows(c, 'SpellLevel') if r['classId'] == cid), key=lambda r: (r['characterLevel'], r['ID'])):
            s = s4.get(r['spell4Id'])
            if not s:
                continue
            base = sb.get(s['spell4BaseIdBaseSpell'])
            if not base or base['ID'] in seen:
                continue
            seen.add(base['ID'])
            tl = sorted(tiers_of.get(base['ID'], []), key=lambda x: x['tierIndex'])
            tl = [t for t in tl if 1 <= t['tierIndex'] <= 9]
            first = next((t for t in tl if t['tierIndex'] == 1), s)
            ab = dict(name(base['localizedTextIdName']), id=base['ID'], lvl=r['characterLevel'], i=icon(base['icon']),
                      s=first['ID'], cd=r4((first.get('spellCoolDown') or 0) / 1000), ct=r4((first.get('castTime') or 0) / 1000),
                      tip=collect(first['localizedTextIdActionBarTooltip']),
                      t=[{'k': t['tierIndex'], 's': t['ID'], 'c': t['abilityPointCost'], 'l': tier_level.get(t['tierIndex'], 0),
                          'tip': collect(t['localizedTextIdLASTier'])} for t in tl if t['tierIndex'] > 1])
            abilities.append(ab)
        if abilities:
            out_classes[cid] = {'abilities': abilities, 'amps': []}

    cats = {}
    for r in rows(c, 'EldanAugmentationCategory'):
        cats[r['ID']] = dict(name(r['localizedTextIdName']), id=r['ID'], t2=r['tier2CostAmount00'], t3=r['tier3CostAmount00'])
    # AMP titles and tooltips are empty in this client: the name is the augment spell's, the text its tooltip.
    # A class takes its own rows; of the classId 0 rows only the inlaid ones (unlocked by an item) are real, the
    # rest are leftovers without a place on the wheel.
    for r in rows(c, 'EldanAugmentation'):
        if r['eldanAugmentationCategoryId'] not in cats:
            continue
        sp = s4.get(r['spell4IdAugment'])
        base = sb.get(sp['spell4BaseIdBaseSpell']) if sp else None
        nm = name(r['localizedTextIdTitle']) or (name(base['localizedTextIdName']) if base else {})
        if not nm or (r['classId'] == 0 and not r['item2IdUnlock']):
            continue
        tip = r['localizedTextIdTooltip'] if any(t.get(r['localizedTextIdTooltip']) for t in langs.values()) else \
            (sp['localizedTextIdActionBarTooltip'] if sp else 0)
        amp = dict(nm, id=r['ID'], cat=r['eldanAugmentationCategoryId'], tier=r['categoryTier'] + 1,
                   cost=r['powerCost'], req=r['eldanAugmentationIdRequired'] or None, row=r['displayRow'], col=r['displayColumn'],
                   unlock=r['item2IdUnlock'] or None, i=icon(base['icon']) if base else None, tip=collect(tip))
        for cid, cl in out_classes.items():
            if r['classId'] in (0, cid):
                cl['amps'].append(dict(amp))

    # fill the tooltips: spell names, effect durations and values
    want = set()
    for tid in texts:
        for t in langs.values():
            for m in MACRO.finditer(t.get(tid) or ''):
                if m.group(1) == 'eff':
                    want.add(int(m.group(2)))
    eff = {e['ID']: e for e in rows(c, 'Spell4Effects') if e['ID'] in want} if want else {}

    def spell_name(i, t):
        s = s4.get(i)
        b = sb.get(s['spell4BaseIdBaseSpell']) if s else None
        return clean(t.get(b['localizedTextIdName'])) if b else '?'

    def fill(text, t):
        def sub(m):
            kind, i, field = m.group(1), int(m.group(2)), (m.group(3) or '').replace('.', '')
            if kind == 'spell':
                # a bare spell link is its name; spell fields (target counts, LAS data, nested tooltips) are not modelled
                return (spell_name(i, t) or '?') if not field else ('' if field == 'cTooltip' else '?')
            e = eff.get(i)
            if not e:
                return '?'
            if field.startswith('duration'):
                return f"{r4((e.get('durationTime') or 0) / 1000)}"
            if field == 'threatPct':
                return f"{r4((e.get('threatMultiplier') or 0) * 100)}%"
            mm = re.match(r'(data|input)(\d+)(pct|percent)?', field)
            if mm:
                bits = e.get('dataBits%02d' % int(mm.group(2))) or 0
                v = f32(bits)
                if not (1e-5 < abs(v) < 1e7):
                    v = bits
                return f'{r4(v * 100)}%' if mm.group(3) in ('pct', 'percent') else f'{r4(v)}'
            return '?'
        return clean(MACRO.sub(sub, text)) if text else None

    def tipped(o):
        tid = o.pop('tip', None)
        if not tid:
            return
        for lang, t in langs.items():
            v = fill(t.get(tid), t)
            if v:
                o[{'en': 'd', 'de': 'dd', 'fr': 'df'}[lang]] = v

    for cl in out_classes.values():
        for ab in cl['abilities']:
            tipped(ab)
            for t in ab['t']:
                tipped(t)
        for amp in cl['amps']:
            if 'tip' in amp:
                tipped(amp)

    xp = {r['ID']: r for r in rows(c, 'XpPerLevel')}
    points = []
    total = 0
    for lvl in range(1, 51):
        total += (xp.get(lvl) or {}).get('abilityPointsPerLevel', 0) or 0
        points.append(total)
    gf = {r['ID']: r for r in rows(c, 'GameFormula')}
    f942 = gf.get(942) or {}
    amp_power = {'start': f942.get('dataint0', 10), 'base': f942.get('dataint01', 4), 'per': f942.get('datafloat0', 1.0)}

    out = {'classes': out_classes, 'cats': cats, 'points': points, 'ampPower': amp_power, 'slotLevels': SLOT_LEVELS}
    json.dump(out, open(os.path.join(a.data, 'las.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    if a.icons and os.path.exists(a.icons):
        known = json.load(open(a.icons, encoding='utf-8'))
        if isinstance(known, list):
            merged = sorted(set(known) | icons)
            json.dump(merged, open(a.icons, 'w', encoding='utf-8'))
    print('  las:', {cid: (len(v['abilities']), len(v['amps'])) for cid, v in out_classes.items()}, flush=True)


if __name__ == '__main__':
    main()
