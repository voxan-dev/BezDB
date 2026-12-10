#!/usr/bin/env python3
"""Data for the character equipper (#/gear) and the rune set page (#/sets).

python3 build_gear.py --client-json DB-json --en en-US.bin --de de-DE.bin [--fr fr-FR.bin] --data out/data

Reads the client tables and the items list build_data.py wrote (out/data/items/list.json: only items that
have a page are offered) and writes out/data/gear/:

    meta.json        classes, races, slots, unit properties, rating formulas, base stats, rune sets
    slot-<key>.json  equippable items per slot with the properties they give
    runes.json       rune items (element, properties, set and set power)

Item properties are computed as the Bezgelor server computes them, so the sheet shows what a character on
Bezgelor gets: apps/bezgelor_world/lib/bezgelor_world/item_properties.ex (a port of NexusForever
ItemInfo.CalculateProperties): item power from the power level (GameFormula 1027/1028/1255, runes
991/65/253), ItemStat x ItemBudget for the explicit stats, plus the implicit Assault/Support Rating,
Armor, Max Health and, for shields, the shield values. Rune slots follow apps/bezgelor_data/lib/
bezgelor_data/runes.ex, rune sets ItemRuneInstance.itemSetId/itemSetPower -> ItemSet -> ItemSetBonus.
"""
import argparse, json, math, os, re, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wslang  # noqa: E402


def rows(client, name):
    p = os.path.join(client, name + '.json')
    if not os.path.exists(p):
        return []
    d = json.load(open(p, encoding='utf-8'))
    return d if isinstance(d, list) else next(iter(d.values()))


def r4(v):
    v = round(float(v), 4)
    return int(v) if v == int(v) else v


def f32(bits):
    v = struct.unpack('<f', struct.pack('<I', int(bits or 0) & 0xFFFFFFFF))[0]
    return 0.0 if (math.isnan(v) or math.isinf(v)) else v


# ---- item properties (Bezgelor ItemProperties) ----
SHIELD_PROPS = {41, 175, 176, 178}


class Calc:
    def __init__(s, c):
        s.gf = {r['ID']: r for r in rows(c, 'GameFormula')}
        s.fam = {r['ID']: r for r in rows(c, 'Item2Family')}
        s.cat = {r['ID']: r for r in rows(c, 'Item2Category')}
        s.typ = {r['ID']: r for r in rows(c, 'Item2Type')}
        s.slot = {r['ID']: r for r in rows(c, 'ItemSlot')}
        s.stat = {r['ID']: r for r in rows(c, 'ItemStat')}
        s.bud = {r['ID']: r for r in rows(c, 'ItemBudget')}
        s.up = {r['ID']: r for r in rows(c, 'UnitProperty2')}

    @staticmethod
    def pw(b, e):
        if b < 0 and e != int(e):
            return 0.0
        if b == 0 and e < 0:
            return 0.0
        return b ** e

    def curve(s, f, pl):
        # e^(f01 x p) x f0 + p^f03 x f02, p = power level - dataint0
        p = pl - f['dataint0']
        return math.exp(f['datafloat01'] * p) * f['datafloat0'] + s.pw(p, f['datafloat03']) * f['datafloat02']

    def item_slot(s, it):
        typ = s.typ.get(it['item2TypeId'])
        return s.slot.get(typ['itemSlotId']) if typ else None

    def props(s, it):
        fam, cat, typ = s.fam.get(it['item2FamilyId']), s.cat.get(it['item2CategoryId']), s.typ.get(it['item2TypeId'])
        if not (fam and cat and typ):
            return {}
        slot = s.slot.get(typ['itemSlotId'])
        sv = lambda k: (slot.get(k) if slot and slot.get(k) is not None else 1.0)  # noqa: E731
        pl = it['powerLevel'] or 0
        fid = fam['ID']
        sec = (fam.get('flags') or 0) | (cat.get('flags') or 0) | (typ.get('flags') or 0)
        sup = it.get('supportPowerPercentage') or 0.0
        if fid == 33:
            f_id = 991 if pl < 50 else 65 if pl < 130 else 253
        else:
            f_id = 1028 if pl < 50 else 1027 if pl < 130 else 1255
        power = s.curve(s.gf[f_id], pl) * sv('armorModifier')
        budgets = {}
        st, bu = s.stat.get(it['itemStatId']), s.bud.get(it['itemBudgetId'])
        if st and bu:
            for k in range(5):
                if st['itemStatTypeEnum%02d' % k] == 1:
                    budgets[st['itemStatData%02d' % k]] = float(bu['budget%02d' % k])
        out = {}
        for p, a in budgets.items():
            e = s.up.get(p)
            if p in SHIELD_PROPS or not e or not (e['flags'] & 4):
                continue
            out[p] = a * power * e['valuePerPoint']
        if not slot or pl == 0:
            return out
        g = s.gf
        if (slot['equippedSlotFlags'] & (1 << 15)) and (sec & 0x400):
            b = lambda p: budgets.get(p, 0.5)  # noqa: E731
            f548, f1260, f1261 = g[548], g[1260], g[1261]
            out[41] = (f548['datafloat03'] * f548['datafloat0'] + pl * f548['datafloat02']) * \
                ((f1260['datafloat01'] - f1260['datafloat0']) * b(41) + f1260['datafloat0'])
            out[175] = (f1261['datafloat01'] - f1261['datafloat0']) * b(175) + f1261['datafloat0']
            out[176] = (f1260['datafloat03'] - f1260['datafloat02']) * b(176) + f1260['datafloat02']
            out[178] = (f1261['dataint0'] - f1261['dataint01']) * (1 - b(178)) + f1261['dataint01']
            return out
        if fid != 26:
            v = s.curve(g[1288 if fid == 2 else 549], pl)
            f2 = g[1265]
            v14 = ((1 - abs(sup)) * f2['datafloat0'] + 1) * (v * sv('armorModifier'))
            v25 = f2['datafloat01'] * v14
            v19 = (sup + 1) * 0.5
            v22 = v14 - v25
            if (it.get('flags') or 0) & 0x8000:
                out[48] = v25 * f2['datafloat02']
                out[49] = v25 * f2['datafloat03']
            out[35] = (1 - v19) * v22
            out[36] = v19 * v22
        if fid == 1:
            f = g[547] if pl < 50 else g[1286] if pl < 120 else g[1287]
            out[42] = (f['datafloat0'] * f['datafloat03'] + f['datafloat02'] * (pl - f['dataint0'])) * \
                ((cat.get('armorModifier') or 0) * sv('armorModifier'))
            f = g[67]
            out[7] = (f['datafloat03'] * f['datafloat0'] + pl * f['datafloat02']) * (sv('armorModifier') * sv('itemLevelModifier'))
        return out


# ---- equipment slots of the sheet: key -> ItemSlot.equippedSlotFlags bit ----
SLOTS = [
    ('weapon', 65536, 'Primärwaffe', 'Primary Weapon', 'Arme principale'),
    ('head', 4, 'Kopf', 'Head', 'Tête'),
    ('shoulder', 8, 'Schultern', 'Shoulders', 'Épaules'),
    ('chest', 1, 'Brust', 'Chest', 'Buste'),
    ('hands', 32, 'Hände', 'Hands', 'Mains'),
    ('legs', 2, 'Beine', 'Legs', 'Jambes'),
    ('feet', 16, 'Füße', 'Feet', 'Pieds'),
    ('shield', 32768, 'Schild', 'Shield', 'Bouclier'),
    ('attachment', 128, 'Waffenmodul', 'Weapon Attachment', 'Accessoire d’arme'),
    ('system', 256, 'Unterstützungssystem', 'Support System', 'Système de soutien'),
    ('augment', 512, 'Schlüssel', 'Key', 'Clé'),
    ('implant', 1024, 'Implantat', 'Implant', 'Implant'),
    ('gadget', 2048, 'Apparatur', 'Gadget', 'Gadget'),
    ('tool', 64, 'Werkzeug', 'Tool', 'Outil'),
]
GEAR_FAMILIES = {1, 2, 15, 28}  # armor, weapon, gear, tool

# rune elements (Bezgelor Runes): Air 1, Water 2, Earth 3, Fire 4, Logic 5, Life 6, Fusion 7
SINGLE = [4, 2, 3, 1, 6, 5, 7]
COMBO = [[4, 2], [4, 3], [4, 1], [4, 6], [4, 5], [2, 3], [2, 1], [2, 6], [2, 5], [3, 1], [3, 6], [3, 5], [1, 6], [1, 5], [6, 5]]
TYPE_ELEMENTS = {}
for t, e in zip(range(352, 359), SINGLE):
    TYPE_ELEMENTS[t] = list(range(1, 8)) if e == 7 else [e]
for t, e in zip(range(419, 426), SINGLE):
    TYPE_ELEMENTS[t] = list(range(1, 8)) if e == 7 else [e]
for t, e in zip(range(404, 419), COMBO):
    TYPE_ELEMENTS[t] = e
for t, e in zip(list(range(426, 432)) + list(range(433, 442)), COMBO):
    TYPE_ELEMENTS[t] = e
ELEMENTS = {1: ('Luft', 'Air', 'Air'), 2: ('Wasser', 'Water', 'Eau'), 3: ('Erde', 'Earth', 'Terre'), 4: ('Feuer', 'Fire', 'Feu'),
            5: ('Logik', 'Logic', 'Logique'), 6: ('Leben', 'Life', 'Vie'), 7: ('Fusion', 'Fusion', 'Fusion')}

# a player's base properties (Bezgelor Spell.PlayerProperties, NexusForever property_base): [property, per level?, value]
BASE = [[7, 1, 200.0], [9, 0, 500.0], [35, 1, 18.0], [36, 1, 18.0], [38, 0, 200.0], [100, 0, 1.0], [101, 0, 0.05], [102, 0, 0.05],
        [112, 0, 0.3], [130, 0, 0.8], [154, 0, 0.05], [155, 0, 0.05], [191, 0, 1.0], [195, 0, 0.3]]
FOCUS = [[5, 0, 1000.0], [107, 0, 0.011], [108, 0, 0.011]]
CLASS_BASE = {3: FOCUS, 4: FOCUS, 7: FOCUS}
# rating property -> [GameFormula, base property] (Bezgelor DamageCalculator @rating_formulas)
RATINGS = {32: [1230, 104], 34: [1231, 102], 47: [1232, 127], 25: [1233, 137], 33: [1235, 101], 43: [1236, 105],
           37: [1242, 157], 58: [1245, 164], 29: [1240, 154], 60: [1270, 112], 59: [1269, 122], 61: [1271, 195],
           57: [1243, 196], 56: [1243, 158], 6: [1237, 107], 63: [1241, 156]}
# Vigor/Intensity 1243, Focus Recovery 1237, Reflect Chance 1241: checked against the game's character sheet
FORMULAS = sorted({f for f, _ in RATINGS.values()} | {1234, 1266, 1274})
# further properties the character sheet reads (CC, cooldown, focus cost, shield, PvP, ratings without a known curve)
SHEET_PROPS = {5, 6, 41, 48, 49, 56, 57, 62, 63, 64, 103, 107, 135, 136, 144, 145, 146, 147, 148, 149, 155, 156, 158, 165,
               166, 167, 168, 169, 170, 175, 176, 177, 178, 196}

JUNK = re.compile(r'^(deprecated?|test\b|zz|\[ph\])', re.I)  # placeholder and test items
MACRO = re.compile(r'\$\((spell|eff)=(\d+)(?:\.([\w.]+))?\)')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--client-json', required=True)
    ap.add_argument('--en', required=True)
    ap.add_argument('--de', required=True)
    ap.add_argument('--fr')
    ap.add_argument('--data', required=True, help='the data folder build_data.py wrote (reads items/list.json, writes gear/)')
    a = ap.parse_args()
    c = a.client_json
    en, de = wslang.read(a.en), wslang.read(a.de)
    fr = wslang.read(a.fr) if a.fr and os.path.exists(a.fr) else {}

    def tidy(s):
        return re.sub(r'\{p:[^}]*\}', '', s).replace('\\n', '\n').strip() if s else s

    def name(tid):
        if not tid:
            return None
        o = {'n': tidy(en.get(tid)), 'nd': tidy(de.get(tid)), 'nf': tidy(fr.get(tid))}
        return {k: v for k, v in o.items() if v}

    calc = Calc(c)
    out = os.path.join(a.data, 'gear')
    os.makedirs(out, exist_ok=True)

    lst = json.load(open(os.path.join(a.data, 'items', 'list.json'), encoding='utf-8'))
    ci = {k: i for i, k in enumerate(lst['cols'])}
    page = {r[ci['id']]: r for r in lst['rows']}

    def nm(i):
        r = page[i]
        o = {'n': r[ci['n']], 'nd': r[ci['nd']], 'i': r[ci['i']]}
        if 'nf' in ci and r[ci['nf']]:
            o['nf'] = r[ci['nf']]
        return o

    quality = {r['ID']: r for r in rows(c, 'ItemQuality')}
    rinst = {r['ID']: r for r in rows(c, 'ItemRuneInstance')}
    profs = {r['ID']: r['bitMask'] for r in rows(c, 'ItemProficiency')}
    bit_slot = {b: k for k, b, *_ in SLOTS}

    def fixed_sockets(inst):
        if not inst or not inst['definedSocketCount']:
            return []
        return [inst['definedSocketType%02d' % i] - 6 for i in range(inst['definedSocketCount'])
                if inst['definedSocketType%02d' % i] >= 7]

    per_slot = {k: [] for k, *_ in SLOTS}
    runes = []
    used_sets = set()
    for it in rows(c, 'Item2'):
        iid = it['ID']
        if iid not in page or JUNK.search(page[iid][ci['n']] or ''):
            continue
        fam = it['item2FamilyId']
        inst = rinst.get(it['itemRuneInstanceId'])
        cat = calc.cat.get(it['item2CategoryId']) or {}
        prof = profs.get(cat.get('itemProficiencyId') or 0, 0)
        try:
            props = {p: r4(v) for p, v in calc.props(it).items() if abs(v) >= 0.0005}
        except (OverflowError, ValueError):  # test items with absurd power levels
            continue
        flat = [x for p, v in sorted(props.items()) for x in (p, v)]
        if fam == 33:
            el = TYPE_ELEMENTS.get(it['item2TypeId'])
            if not el:
                continue
            st, pw = (inst['itemSetId'], inst['itemSetPower']) if inst and inst['itemSetId'] else (0, 0)
            if st:
                used_sets.add(st)
            runes.append(dict(nm(iid), id=iid, q=it['itemQualityId'], rl=it['requiredLevel'], pl=it['powerLevel'],
                              cls=it['classRequired'], el=el, p=flat, s=st, sp=pw))
            continue
        if fam not in GEAR_FAMILIES:
            continue
        slot = calc.item_slot(it)
        key = bit_slot.get(slot['equippedSlotFlags']) if slot else None
        if not key:
            continue
        fixed = fixed_sockets(inst)
        q = quality.get(it['itemQualityId']) or {}
        maxr = 0
        if fixed or (fam in (1, 2) and it['itemQualityId'] >= 3):
            base = inst['socketCountMax'] if inst and inst.get('socketCountMax') else q.get('maxRunes', 0)
            maxr = min(max(base, len(fixed)), 8)
        # classRequired and raceRequired are bit masks: class id N is bit 1 << (N - 1)
        row = dict(nm(iid), id=iid, q=it['itemQualityId'], rl=it['requiredLevel'], pl=it['powerLevel'], p=flat)
        for k, v in (('cls', it['classRequired']), ('race', it['raceRequired']), ('fac', it['faction2IdRequired']),
                     ('pf', prof), ('rs', maxr), ('fx', fixed), ('pvp', 1 if (it.get('flags') or 0) & 0x8000 else 0),
                     ('sup', r4(it['supportPowerPercentage']) if it.get('supportPowerPercentage', -1) not in (-1, 0, None) else 0)):
            if v:
                row[k] = v
        per_slot[key].append(row)

    # weapons held in both hands (pistols, claws …): their ItemDisplay has a left-hand model too.
    # Display as in build_models.gear_displays: Item2.itemDisplayId, else ItemDisplaySourceEntry
    disp = {r['ID']: r for r in rows(c, 'ItemDisplay')}
    if disp and per_slot.get('weapon'):
        source = {}
        for r in rows(c, 'ItemDisplaySourceEntry'):
            source.setdefault((r['itemSourceId'], r['item2TypeId']), []).append(r)
        it2 = {r['ID']: r for r in rows(c, 'Item2')}
        for r in per_slot['weapon']:
            it = it2.get(r['id'])
            if not it:
                continue
            d = it['itemDisplayId']
            if not d:
                cand = source.get((it.get('itemSourceId'), it['item2TypeId']), [])
                lvl = it.get('powerLevel') or it.get('requiredItemLevel') or 0
                cand = sorted(cand, key=lambda x: (not (x['itemMinLevel'] <= lvl <= x['itemMaxLevel']), x['ID']))
                d = next((x['itemDisplayId'] for x in cand if x['itemDisplayId']), 0)
            if (disp.get(d) or {}).get('objectModelL'):
                r['wl'] = 1
        print('gear: two-handed displays for', sum(1 for r in per_slot['weapon'] if r.get('wl')), 'weapons')

    # fixed drops: where an item comes from a boss rather than as a random world drop. A creature counts
    # when it is a group boss (rank >= 4 and elite >= 1, not rank 6 = objects) or was seen dropping the
    # item at least 20 times; those creatures must make up at least half of all sightings (Jabbithole c).
    # Item detail drops -> creature zone -> zone name; the picker lists it and searches by it.
    want = {r['id'] for items in per_slot.values() for r in items}
    cre_l = json.load(open(os.path.join(a.data, 'creatures', 'list.json'), encoding='utf-8'))
    cc = {k: i for i, k in enumerate(cre_l['cols'])}
    cre = {r[cc['id']]: (r[cc['zone']], r[cc['rank']] or 0, r[cc['elite']] or 0) for r in cre_l['rows']}
    zon_l = json.load(open(os.path.join(a.data, 'zones', 'list.json'), encoding='utf-8'))
    zc = {k: i for i, k in enumerate(zon_l['cols'])}
    zn = {r[zc['id']]: {k: r[zc[k]] for k in ('n', 'nd', 'nf') if k in zc and r[zc[k]]} for r in zon_l['rows']}
    # sub-maps (The Oculus, Genetic Archives - Act 2, Bio-Dome 4) -> top map of the instance or zone
    # (Datascape, Genetic Archives, Farside): Jabbithole zone game_id = MapZone.ID, follow mapZoneIdParent
    mz = {r['ID']: r for r in rows(c, 'MapZone')}
    if mz:
        for f in os.listdir(os.path.join(a.data, 'zones')):
            if f[:-5].isdigit():
                for k, d in json.load(open(os.path.join(a.data, 'zones', f), encoding='utf-8')).items():
                    m, seen = mz.get(d.get('game_id')), set()
                    while m and m['mapZoneIdParent'] in mz and m['ID'] not in seen:
                        seen.add(m['ID'])
                        m = mz[m['mapZoneIdParent']]
                    top = name(m['localizedTextIdName']) if m else None
                    if top and top.get('n'):
                        zn[int(k)] = top
    drops = {}
    idir = os.path.join(a.data, 'items')
    for f in os.listdir(idir):
        if f[:-5].isdigit():
            for k, d in json.load(open(os.path.join(idir, f), encoding='utf-8')).items():
                if int(k) in want and d.get('drops'):
                    drops[int(k)] = d['drops']

    def boss(c):
        z, rank, elite = cre.get(c['id'], (None, 0, 0))
        if 'loot unit' in (c.get('n') or '').lower():
            return False
        return (rank >= 4 and rank != 6 and elite >= 1) or (c.get('c') or 0) >= 20

    for items in per_slot.values():
        for r in items:
            ds = drops.get(r['id']) or []
            total = sum(c.get('c') or 1 for c in ds)
            bs = sorted((c for c in ds if boss(c)), key=lambda c: -(c.get('c') or 1))
            if not bs or sum(c.get('c') or 1 for c in bs) * 2 < total:
                continue
            out_, seen = [], set()
            for cr in bs:
                z = zn.get(cre.get(cr['id'], (None,))[0]) or {}
                key = (cr.get('n'), z.get('n'))
                if key in seen:
                    continue
                seen.add(key)
                out_.append(dict({k: cr[k] for k in ('n', 'nd', 'nf') if cr.get(k)}, id=cr['id'], z=z))
            r['dr'] = out_[:3]
    print('gear: fixed drops for', sum(1 for items in per_slot.values() for r in items if r.get('dr')), 'items')

    for k, items in per_slot.items():
        items.sort(key=lambda r: (-r['pl'], -r['q'], r['n'] or ''))
        json.dump(items, open(os.path.join(out, f'slot-{k}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    runes.sort(key=lambda r: (-r['pl'], -r['q'], r['n'] or ''))
    json.dump(runes, open(os.path.join(out, 'runes.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    # ---- set bonus spells: name and tooltip, with the simple macros filled in ----
    spells = {r['ID']: r for r in rows(c, 'Spell4')}
    sbase = {r['ID']: r for r in rows(c, 'Spell4Base')}
    bonuses = {r['ID']: r for r in rows(c, 'ItemSetBonus')}
    want_eff = set()
    texts = {}
    for st in rows(c, 'ItemSet'):
        for i in range(12):
            b = bonuses.get(st['itemSetBonusId%02d' % i])
            if b and b['spell4Id'] and b['spell4Id'] in spells:
                tid = spells[b['spell4Id']]['localizedTextIdActionBarTooltip']
                texts[b['spell4Id']] = tid
                for lang in (en, de, fr):
                    for m in MACRO.finditer(lang.get(tid) or ''):
                        if m.group(1) == 'eff':
                            want_eff.add(int(m.group(2)))
    effects = {}
    if want_eff:
        for e in rows(c, 'Spell4Effects'):
            if e['ID'] in want_eff:
                effects[e['ID']] = e

    def spell_name(sid, lang):
        s = spells.get(sid)
        b = sbase.get(s['spell4BaseIdBaseSpell']) if s else None
        return (lang.get(b['localizedTextIdName']) if b else None) or '?'

    def fill(text, lang):
        def sub(m):
            kind, i, field = m.group(1), int(m.group(2)), (m.group(3) or '').replace('.', '')
            if kind == 'spell':
                return spell_name(i, lang) if not field else ('' if field == 'cTooltip' else '?')
            e = effects.get(i)
            if not e:
                return '?'
            if field == 'durationMS':
                return f"{r4((e.get('durationTime') or 0) / 1000)}"
            if field == 'threatPct':
                return f"{r4((e.get('threatMultiplier') or 0) * 100)}%"
            mm = re.match(r'(data|input)(\d+)(pct|percent)?', field)
            if mm:
                bits = e.get('dataBits%02d' % int(mm.group(2))) or 0
                v = f32(bits)
                if not (1e-5 < abs(v) < 1e7):
                    v = bits
                if mm.group(3):
                    return f'{r4(v * 100)}%'
                return f'{r4(v)}'
            return '?'
        return MACRO.sub(sub, text).replace('\\n', '\n').strip() if text else text

    sets = {}
    for st in rows(c, 'ItemSet'):
        if st['ID'] not in used_sets:
            continue
        bl = []
        for i in range(12):
            b = bonuses.get(st['itemSetBonusId%02d' % i])
            if not b:
                continue
            e = {'pw': b['requiredPower']}
            if b['unitProperty2Id']:
                e['p'] = b['unitProperty2Id']
                if b['offset']:
                    e['off'] = r4(b['offset'])
                elif b['scalar']:
                    e['sc'] = r4(b['scalar'])
            if b['spell4Id']:
                tid = texts.get(b['spell4Id'])
                e['spell'] = {'id': b['spell4Id'], 'n': spell_name(b['spell4Id'], en), 'nd': spell_name(b['spell4Id'], de),
                              'nf': spell_name(b['spell4Id'], fr) if fr else None,
                              'd': fill(en.get(tid), en), 'dd': fill(de.get(tid), de), 'df': fill(fr.get(tid), fr) if fr else None}
            bl.append(e)
        sets[st['ID']] = dict(name(st['localizedTextId']) or {'n': f'Set {st["ID"]}'}, b=sorted(bl, key=lambda x: x['pw']))

    # ---- classes, races, properties ----
    classes = []
    for r in rows(c, 'Class'):
        classes.append(dict(name(r['localizedTextId']), id=r['ID'], pf=r['startingItemProficiencies']))
    combos = {}
    for r in rows(c, 'CharacterCreation'):
        if r['raceId'] and r['classId'] and r['factionId'] in (166, 167) and not r.get('costumeOnly'):
            combos.setdefault(r['raceId'], {}).setdefault(r['factionId'], set()).add(r['classId'])
    races = []
    for r in rows(c, 'Race'):
        if r['ID'] in combos:
            races.append(dict(name(r['localizedTextId']), id=r['ID'],
                              fac={str(f): sorted(cl) for f, cl in combos[r['ID']].items()}))
    used_props = set()
    for items in per_slot.values():
        for it in items:
            used_props.update(it['p'][0::2])
    for r in runes:
        used_props.update(r['p'][0::2])
    for s in sets.values():
        used_props.update(b['p'] for b in s['b'] if 'p' in b)
    used_props.update(p for p, *_ in BASE)
    used_props.update(RATINGS)
    used_props.update(SHEET_PROPS)
    used_props.update(b for _, b in RATINGS.values())
    props = {}
    for p in sorted(used_props):
        u = calc.up.get(p)
        if not u:
            continue
        props[p] = dict(name(u['localizedTextId']) or {'n': u['enumName']}, e=u['enumName'], d=r4(u['defaultValue']),
                        o=u['tooltipDisplayOrder'])
    meta = {
        'slots': [{'k': k, 'b': b, 'nd': d, 'n': e, 'nf': f} for k, b, d, e, f in SLOTS],
        'classes': classes, 'races': races,
        'factions': {'166': name(next((r['localizedTextIdName'] for r in rows(c, 'Faction2') if r['ID'] == 166), 0)),
                     '167': name(next((r['localizedTextIdName'] for r in rows(c, 'Faction2') if r['ID'] == 167), 0))},
        'props': props, 'base': BASE, 'classBase': CLASS_BASE, 'ratings': RATINGS,
        'formulas': {f: {k: calc.gf[f][k] for k in ('dataint0', 'dataint01', 'datafloat0', 'datafloat01', 'datafloat02', 'datafloat03')}
                     for f in FORMULAS if f in calc.gf},
        'profs': {r['ID']: dict(name(r['localizedTextIdString']) or {}, b=r['bitMask']) for r in rows(c, 'ItemProficiency') if r['bitMask']},
        'elements': {k: {'nd': d, 'n': e, 'nf': f} for k, (d, e, f) in ELEMENTS.items()},
        'qualityRunes': {r['ID']: [r['defaultRunes'], r['maxRunes']] for r in quality.values()},
        'sets': sets,
        'counts': {k: len(v) for k, v in per_slot.items()} | {'runes': len(runes)},
    }
    json.dump(meta, open(os.path.join(out, 'meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('  gear:', meta['counts'], 'sets:', len(sets), flush=True)


if __name__ == '__main__':
    main()
