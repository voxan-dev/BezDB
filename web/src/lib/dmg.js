// Spell damage numbers: the client's EffectValue as Bezgelor ports it
// (apps/bezgelor_world/lib/bezgelor_world/spell/damage_calculator.ex, base_value/3):
//
//   multiplier * (stat_part + (type_base + unit_part) * type_multiplier)
//
// stat_part = sum of coefficient x stat (Assault Power = Assault Rating x GameFormula 1266 f0), rounded half
// away from zero, capped for creatures by GameFormula 712: above (level x 70 + 100) x mean coefficient it
// flattens out (at most doubles). Values are base hits: before variance, armor, crits, glancing and the
// server's own damage scaling. Data: data/dmg.json (pipeline/spell_fx.py), spell fx in the spell details.
import { D } from './base.js';
import { tx } from './i18n.js';

let consts;
export function loadConsts() {
  if (!consts) {
    consts = fetch(`${D}data/dmg.json`, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  }
  return consts;
}

/** A creature's default property p at a level (CreatureLevel, no archetype/difficulty/tier multipliers). */
export function prop(C, level, p) {
  const row = C.props[String(p)];
  if (!row) return 0;
  const i = C.levels.indexOf(level);
  return row[i < 0 ? (level < C.levels[0] ? 0 : row.length - 1) : i] ?? 0;
}

const STAT = { 1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 11: 40 };
const STATP = new Set([1, 2, 3, 4, 5, 11, 12, 13]);
// parameter types that scale with the TARGET (or with something the page can't know): shown as a share
export const TARGET = {
  7: { de: 'max. Lebenspunkte des Ziels', en: 'target max health', fr: 'santé max. de la cible' },
  19: { de: 'aktuelle Lebenspunkte des Ziels', en: 'target current health', fr: 'santé actuelle de la cible' },
  21: { de: 'fehlende Lebenspunkte des Ziels', en: 'target missing health', fr: 'santé manquante de la cible' },
  15: { de: 'Schild des Ziels', en: 'target shield', fr: 'bouclier de la cible' },
  17: { de: 'max. Schild des Ziels', en: 'target max shield', fr: 'bouclier max. de la cible' },
  22: { de: 'fehlender Schild des Ziels', en: 'target missing shield', fr: 'bouclier manquant de la cible' },
  25: { de: 'fehlende eigene Lebenspunkte', en: 'own missing health', fr: 'santé manquante du lanceur' },
  14: { de: 'eigener Schild', en: 'own shield', fr: 'bouclier du lanceur' },
  16: { de: 'eigener max. Schild', en: 'own max shield', fr: 'bouclier max. du lanceur' },
  26: { de: 'eigener fehlender Schild', en: 'own missing shield', fr: 'bouclier manquant du lanceur' },
};

export const PARAM = {
  1: { de: 'Brutalität', en: 'Brutality', fr: 'Brutalité' }, 2: { de: 'Finesse', en: 'Finesse', fr: 'Finesse' },
  3: { de: 'Technologie', en: 'Tech', fr: 'Technologie' }, 4: { de: 'Mumm', en: 'Moxie', fr: 'Cran' },
  5: { de: 'Einsicht', en: 'Insight', fr: 'Perspicacité' }, 11: { de: 'Ausdauer', en: 'Grit', fr: 'Robustesse' },
  12: { de: 'Angriffskraft', en: 'Assault Power', fr: 'Puissance d’attaque' },
  13: { de: 'Unterstützungskraft', en: 'Support Power', fr: 'Puissance de soutien' },
  8: { de: 'eigene max. LP', en: 'own max health', fr: 'santé max. du lanceur' },
  23: { de: 'eigene akt. LP', en: 'own current health', fr: 'santé actuelle du lanceur' },
  10: { de: 'Stufe', en: 'level', fr: 'niveau' }, 18: { de: 'Stufenbudget', en: 'level budget', fr: 'budget de niveau' },
  ...TARGET,
};

export const KIND = {
  5: { de: 'Lebensentzug', en: 'Transference', fr: 'Transfert' },
  8: { de: 'Schaden', en: 'Damage', fr: 'Dégâts' },
  10: { de: 'Heilung', en: 'Heal', fr: 'Soin' },
  12: { de: 'Schaden (entfernungsabh.)', en: 'Damage (by distance)', fr: 'Dégâts (selon distance)' },
  0x1d: { de: 'Absorption', en: 'Absorb', fr: 'Absorption' },
  0x21: { de: 'Schaden (verteilt)', en: 'Damage (split)', fr: 'Dégâts (répartis)' },
  0x76: { de: 'Schildheilung', en: 'Shield heal', fr: 'Soin de bouclier' },
  0x8a: { de: 'Schildschaden', en: 'Shield damage', fr: 'Dégâts au bouclier' },
};
export const DTYPE = {
  1: { de: 'Physisch', en: 'Physical', fr: 'Physique' },
  2: { de: 'Technologie', en: 'Tech', fr: 'Technologie' },
  3: { de: 'Magie', en: 'Magic', fr: 'Magie' },
};
export const isHeal = (e) => e.k === 10 || e.k === 0x76;

function levelBudget(C, level) {
  const g = C.gf;
  const mid = g['65'], high = g['253'], low = g['991'];
  let f, x;
  if (level < mid.dataint0) { f = low; x = level - low.dataint0; }
  else if (level < high.dataint0) { f = mid; x = level - mid.dataint0; }
  else { f = high; x = level - high.dataint0; }
  const pw = f.datafloat03 === 0 ? 1 : x === 0 ? 0 : x < 0 && f.datafloat03 !== Math.trunc(f.datafloat03) ? 0 : Math.pow(x, f.datafloat03);
  return f.datafloat0 * Math.exp(f.datafloat01 * x) + f.datafloat02 * pw;
}

/**
 * The caster at a level: a creature with recorded stats ({lv, ap, spw, hp}, Assault Power = recorded value)
 * scaled along the level table to `level`, or a default creature of that level (CreatureLevel) when none.
 */
export function caster(C, level, rec) {
  const f0 = C.gf['1266'].datafloat0 || 0.25, f1 = C.gf['1266'].datafloat01 || 0.25;
  const base = { lv: level, ap: prop(C, level, 35) * f0, spw: prop(C, level, 36) * f1, hp: prop(C, level, 7) };
  if (!rec || !rec.ap) return base;
  const lv0 = rec.lv || level;
  const sc = (p, v) => (v ? (v * prop(C, level, p)) / (prop(C, lv0, p) || prop(C, level, p) || 1) : base[p === 35 ? 'ap' : p === 36 ? 'spw' : 'hp']);
  return { lv: level, ap: sc(35, rec.ap), spw: sc(36, rec.spw), hp: sc(7, rec.hp) };
}

/** Base value of one effect for a caster: {v, pct: [[target type, share], ...], capped} */
export function value(C, e, c) {
  let sp = 0, unit = 0;
  const pct = [];
  for (const [t, v] of e.p) {
    if (t in STAT) sp += prop(C, c.lv, STAT[t]) * v;
    else if (t === 12) sp += c.ap * v;
    else if (t === 13) sp += c.spw * v;
    else if (t === 8 || t === 23) unit += c.hp * v;
    else if (t === 10) unit += c.lv * v;
    else if (t === 18) unit += levelBudget(C, c.lv) * v;
    else if (t in TARGET) pct.push([t, v]);
  }
  sp = sp >= 0 ? Math.floor(sp + 0.5) : Math.ceil(sp - 0.5);
  const typed0 = (e.b + unit) * e.m;
  const f = C.gf['712'];
  const perLevel = f.datafloat0 || 70, offset = f.datafloat01 || 100, growth = f.datafloat02 || 1, divisor = f.datafloat03 || 2;
  const sv = e.p.filter(([t]) => STATP.has(t)).map(([, v]) => v);
  const mean = sv.length ? Math.abs(sv.reduce((a, b) => a + b, 0) / sv.length) : 0;
  const cap = (c.lv * perLevel + offset) * mean;
  const div = (x) => (divisor === 0 ? 0 : x / divisor);
  let sp2, capped = false;
  if (sp <= cap) sp2 = div(sp);
  else {
    const ex = cap === 0 ? 0 : (sp - cap) / cap;
    sp2 = ((1 - Math.exp(-ex)) * growth + 1) * div(cap);
    capped = true;
  }
  const floor = e.k === 8 || e.k === 5 || e.k === 0x8a ? 0 : 1;
  const mult = Math.max(floor, C.props[String(140 + e.dt)] ? prop(C, c.lv, 140 + e.dt) : 1);
  return { v: mult * (sp2 + div(typed0)), pct: pct.map(([t, v]) => [t, (v * e.m * mult) / divisor]), capped };
}

export const ticks = (e) => (e.tk && e.du ? Math.floor(e.du / e.tk) : 0);

/** "× 1.2 Assault Power + 50 % own max health" */
export function coeffText(e, L) {
  const parts = e.p.map(([t, v]) => (TARGET[t] || t === 8 || t === 23 ? `${+(v * 100).toFixed(2)} % ${L(PARAM[t])}` : `${+v.toFixed(4)} × ${L(PARAM[t]) || '#' + t}`));
  if (e.b) parts.push(String(e.b));
  return parts.join(' + ') + (e.m && e.m !== 1 ? ` (× ${+e.m.toFixed(3)})` : '');
}

const SHAPE = {
  0: (p) => tx(`Kreis, Radius ${p[0]} m`, `circle, radius ${p[0]} m`, `cercle, rayon ${p[0]} m`),
  1: (p) => tx(`Ring ${p[0]}–${p[1]} m`, `ring ${p[0]}–${p[1]} m`, `anneau ${p[0]}–${p[1]} m`),
  2: (p) => tx(`Quadrat ${p[0]} × ${p[2] ?? p[0]} m`, `square ${p[0]} × ${p[2] ?? p[0]} m`, `carré ${p[0]} × ${p[2] ?? p[0]} m`),
  3: (p) => tx(`Kreuz ${p[0]} × ${p[2] ?? 0} m`, `cross ${p[0]} × ${p[2] ?? 0} m`, `croix ${p[0]} × ${p[2] ?? 0} m`),
  4: (p) => tx(`Kegel ${p[1]} m, ${p[2]}°`, `cone ${p[1]} m, ${p[2]}°`, `cône ${p[1]} m, ${p[2]}°`),
  5: (p) => tx(`Tortenstück ${p[1]} m, ${p[2]}°`, `pie ${p[1]} m, ${p[2]}°`, `part ${p[1]} m, ${p[2]}°`),
  7: (p) => tx(`Rechteck ${p[0]} × ${p[2] ?? 0} m`, `rectangle ${p[0]} × ${p[2] ?? 0} m`, `rectangle ${p[0]} × ${p[2] ?? 0} m`),
  8: (p) => tx(`Langer Kegel ${p[1]} m, ${p[2]}°`, `long cone ${p[1]} m, ${p[2]}°`, `cône long ${p[1]} m, ${p[2]}°`),
};
export function shapeText(t) {
  const p = t.p || [];
  const s = SHAPE[t.s] ? SHAPE[t.s](p) : tx('Form', 'shape', 'forme') + ` ${t.s} [${p.join(', ')}]`;
  return t.t && t.t[1] ? `${s} · ${(t.t[0] / 1000).toFixed(1)}–${(t.t[1] / 1000).toFixed(1)} s` : s;
}
