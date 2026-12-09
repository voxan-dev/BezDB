#!/usr/bin/env python3
"""Spell damage data for the spell and creature pages: what each Spell4 does (damage, heal, shield
effects with their coefficients, difficulty, ticks) and its telegraphs, plus the per-level tables the
page needs to turn coefficients into numbers (web/src/lib/dmg.js holds the formula).

The formula is the client's EffectValue as Bezgelor ports it
(apps/bezgelor_world/lib/bezgelor_world/spell/damage_calculator.ex, base_value/3):

    multiplier * (stat_part + (type_base + unit_part) * type_multiplier)

with a non-player caster's stat part capped by GameFormula 712. Coefficients (parameterType/Value)
stay as they are; the page multiplies them with the caster's stats for the level chosen.

Used by build_data.py: load(client_json_dir) -> SpellFx with .of(spell4_id) and .consts().
"""
import json, math, os, struct

# SpellEffectType with a value (Bezgelor DamageCalculator): Transference, Damage, Heal, DistanceDependentDamage,
# Absorption, DistributedDamage, HealShields, DamageShields
VALUE_TYPES = {5, 8, 10, 12, 0x1D, 0x21, 0x76, 0x8A}
# Proxy effects run another Spell4 (dataBits00); their effects count for the spell that triggers them.
PROXY_TYPES = {19, 25, 26, 94, 96}
# UnitProperty2 values a caster's level decides (CreatureLevel): Strength..Wisdom, BaseHealth, AssaultRating,
# SupportRating, Stamina, DamageDealtMultiplier 140-145
PROPS = [0, 1, 2, 3, 4, 7, 35, 36, 40, 140, 141, 142, 143, 144, 145]


def f32(bits):
    v = struct.unpack('<f', struct.pack('<I', int(bits or 0) & 0xFFFFFFFF))[0]
    return 0.0 if (math.isnan(v) or math.isinf(v)) else v


def _rows(client, name):
    p = os.path.join(client, name + '.json')
    if not os.path.exists(p):
        return []
    with open(p, encoding='utf-8') as fh:
        d = json.load(fh)
    return d if isinstance(d, list) else next(iter(d.values()))


def _numbered(r, prefix):
    keys = sorted((k for k in r if k.startswith(prefix) and k[len(prefix):].isdigit()), key=lambda k: int(k[len(prefix):]))
    return [r[k] for k in keys]


def _r(v, n=4):
    v = round(float(v), n)
    return int(v) if v == int(v) else v


class SpellFx:
    def __init__(s, client):
        s.eff = {}
        for e in _rows(client, 'Spell4Effects'):
            s.eff.setdefault(e.get('spellId'), []).append(e)
        s.tel = {}
        for t in _rows(client, 'Spell4Telegraph'):
            s.tel.setdefault(t.get('spell4Id'), []).append(t.get('telegraphDamageId'))
        s.td = {r['ID']: r for r in _rows(client, 'TelegraphDamage')}
        s.pre = {r['ID']: r for r in _rows(client, 'Prerequisite')}
        s.gf = {r['ID']: r for r in _rows(client, 'GameFormula')}
        s.up = {r['ID']: r for r in _rows(client, 'UnitProperty2')}
        s.cl = {r['ID']: _numbered(r, 'unitPropertyValue') for r in _rows(client, 'CreatureLevel')}
        s._memo = {}
        print(f'  spell effects: {len(s.eff)} spells, {len(s.tel)} with telegraphs, {len(s.cl)} creature levels', flush=True)

    def ok(s):
        return bool(s.eff)

    def difficulty(s, e):
        """'N' or 'V' when a prerequisite of type 143 (instance difficulty) gates the effect."""
        for k in ('prerequisiteIdTargetApply', 'prerequisiteIdCasterApply'):
            p = s.pre.get(e.get(k) or 0)
            if not p:
                continue
            for i in range(3):
                if (p.get(f'prerequisiteTypeId{i}') or p.get(f'prerequisiteTypeId{i:02d}')) == 143:
                    return 'V' if (p.get(f'value{i}') or p.get(f'value{i:02d}')) else 'N'
        return None

    def effect(s, e):
        typ = e.get('effectType') or 0
        params = [[e.get(f'parameterType0{i}') or 0, _r(e.get(f'parameterValue0{i}') or 0)] for i in range(4)]
        params = [p for p in params if p[0]]
        if typ == 5:
            tm, tb = f32(e.get('dataBits02')), e.get('dataBits03') or 0
        elif typ in (8, 10, 12, 0x21, 0x76, 0x8A):
            tm, tb = f32(e.get('dataBits00')), e.get('dataBits01') or 0
        else:
            tm, tb = 1.0, 0
        if not params and not tb:
            return None
        o = {'k': typ, 'dt': e.get('damageType') or 0, 'p': params, 'm': _r(tm), 'b': tb}
        for src, key in (('tickTime', 'tk'), ('durationTime', 'du'), ('delayTime', 'dl')):
            if e.get(src):
                o[key] = e[src]
        d = s.difficulty(e)
        if d:
            o['df'] = d
        return o

    def telegraph(s, tid):
        t = s.td.get(tid)
        if not t:
            return None
        p = [_r(t.get(f'param{i:02d}') or 0, 1) for i in range(6)]
        while p and p[-1] == 0:
            p.pop()
        o = {'s': t.get('damageShapeEnum') or 0, 'p': p}
        if t.get('telegraphTimeStartMs') or t.get('telegraphTimeEndMs'):
            o['t'] = [t.get('telegraphTimeStartMs') or 0, t.get('telegraphTimeEndMs') or 0]
        return o

    def of(s, sid, depth=0, seen=None):
        """{'e': [effects], 'tg': [telegraphs]} of a Spell4, following proxy effects up to three spells deep;
        an effect from a proxied spell carries 'via' (that Spell4 id). None when the spell has neither."""
        if sid in s._memo and depth == 0:
            return s._memo[sid]
        seen = seen or set()
        seen.add(sid)
        fx, tg = [], []
        for e in sorted(s.eff.get(sid, []), key=lambda e: e.get('orderIndex') or 0):
            typ = e.get('effectType') or 0
            if typ in VALUE_TYPES:
                o = s.effect(e)
                if o:
                    if depth:
                        o['via'] = sid
                    fx.append(o)
            elif typ in PROXY_TYPES and depth < 3:
                sub = e.get('dataBits00') or 0
                if sub and sub not in seen:
                    r = s.of(sub, depth + 1, seen)
                    if r:
                        fx += r.get('e', [])
                        tg += r.get('tg', [])
        for tid in s.tel.get(sid, []):
            t = s.telegraph(tid)
            if t and t not in tg:
                tg.append(t)
        out = {k: v for k, v in (('e', fx[:24]), ('tg', tg[:12])) if v} or None
        if depth == 0:
            s._memo[sid] = out
        return out

    def prop(s, level, p):
        """A creature's default UnitProperty2 value at a level, before archetype/difficulty/tier multipliers."""
        u = s.up.get(p) or {}
        default = float(u.get('defaultValue') or 0)
        if (u.get('flags') or 0) & 1:
            return default
        row = s.cl.get(max(s.cl) if p >= 100 else level) or []
        idx = p - 100 if p >= 100 else p
        return float(row[idx]) if idx < len(row) else default

    def consts(s):
        g = lambda i: {k: s.gf.get(i, {}).get(k) or 0 for k in ('dataint0', 'datafloat0', 'datafloat01', 'datafloat02', 'datafloat03')}  # noqa: E731
        levels = sorted(l for l in s.cl if 1 <= l <= 60)
        table = {str(p): [_r(s.prop(l, p) + (14 * s.prop(l, 40) if p == 7 else 0), 3) for l in levels] for p in PROPS}
        return {'levels': levels, 'props': table, 'gf': {str(i): g(i) for i in (65, 253, 712, 991, 1266)}}


def load(client):
    return SpellFx(client)
