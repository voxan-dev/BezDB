import { D } from './base.js';
import { isHidden } from './data.js';
// Character equipper: data loading and the character sheet maths.
//
// The numbers follow the Bezgelor server (see pipeline/build_gear.py): a player's base properties
// (BezgelorWorld.Spell.PlayerProperties) plus the equipped items' and runes' properties (precomputed per item),
// then rune set bonuses (offsets add, scalars multiply). Ratings become percentages with the client's rating
// routine as BezgelorWorld.Spell.DamageCalculator.rating_value/4 has it.

const cache = new Map();
function load(path) {
  if (!cache.has(path)) {
    const p = fetch(`${D}data/gear/${path}`, { cache: 'no-cache' }).then((r) => {
      if (!r.ok) throw new Error(`${path}: ${r.status}`);
      return r.json();
    });
    p.catch(() => cache.delete(path));
    cache.set(path, p);
  }
  return cache.get(path);
}

export const gearMeta = () => load('meta.json');
const visible = (rows) => rows.filter((r) => !isHidden(r.n, r.nd, r.nf));
export const slotItems = (k) => load(`slot-${k}.json`).then(visible);
export const runeItems = () => load('runes.json').then(visible);

/** {property: value} of a flat [p, v, p, v …] list. */
export function propsOf(flat) {
  const o = {};
  for (let i = 0; i < (flat?.length || 0); i += 2) o[flat[i]] = flat[i + 1];
  return o;
}

/** Can a character of this class, race, faction and level wear the item? */
export function wearable(it, ch, cls) {
  if (!it) return false;
  if (it.rl && it.rl > ch.lvl) return false;
  if (it.cls && !(it.cls & (1 << (ch.cls - 1)))) return false;
  if (it.race && !(it.race & (1 << (ch.race - 1)))) return false;
  if (it.fac && String(it.fac) !== String(ch.fac)) return false;
  if (it.pf && cls && !(it.pf & cls.pf)) return false;
  return true;
}

/** Can a rune go into a slot of this element (1-7; 7 = Fusion takes any rune, a Fusion rune fits any slot)? */
export function runeFits(rune, el) {
  if (!rune) return false;
  if (!el || el === 7) return true;
  return rune.el.includes(7) || rune.el.includes(el);
}

/** The rune slots an item has: fixed ones with their element, the rest free (0 = any element). */
export function runeSlots(it) {
  if (!it?.rs) return [];
  const out = [];
  for (let i = 0; i < it.rs; i++) out.push(it.fx?.[i] || 0);
  return out;
}

export function baseProps(meta, clsId, lvl) {
  const o = {};
  for (const [p, perLevel, v] of [...meta.base, ...(meta.classBase[clsId] || [])]) o[p] = perLevel ? v * lvl : v;
  return o;
}

/**
 * Totals of a build: { props, sets: [{id, power, set, active: [bonus …]}] }.
 * `items` = {slot: item}, `runes` = {slot: [rune|null …]}.
 */
export function totals(meta, ch, items, runes) {
  const props = baseProps(meta, ch.cls, ch.lvl);
  const add = (flat) => { for (let i = 0; i < flat.length; i += 2) props[flat[i]] = (props[flat[i]] ?? 0) + flat[i + 1]; };
  const power = {};
  for (const [k, it] of Object.entries(items)) {
    if (!it) continue;
    add(it.p);
    for (const r of runes[k] || []) {
      if (!r) continue;
      add(r.p);
      if (r.s) power[r.s] = (power[r.s] || 0) + (r.sp || 0);
    }
  }
  const sets = [];
  const def = (p) => meta.props[p]?.d ?? 0;
  const scal = [];
  for (const [id, pw] of Object.entries(power)) {
    const set = meta.sets[id];
    if (!set) continue;
    const active = set.b.filter((b) => b.pw <= pw);
    for (const b of active) {
      if (!b.p) continue;
      if (b.off) props[b.p] = (props[b.p] ?? def(b.p)) + b.off;
      else if (b.sc) scal.push(b);
    }
    sets.push({ id: Number(id), power: pw, set, active });
  }
  for (const b of scal) props[b.p] = (props[b.p] ?? def(b.p)) * b.sc;
  sets.sort((a, b) => b.power - a.power);
  return { props, sets };
}

/** The client's rating routine (Bezgelor DamageCalculator.rating_value/4): a fraction, capped by the formula. */
export function ratingValue(f, level, rating, base) {
  if (!f) return base;
  const offset = f.dataint0 || 0;
  const soft = f.datafloat02 || 0;
  const k = (f.datafloat0 || 0) / Math.max(level, 1) * (f.datafloat01 || 0);
  let pct;
  if (k <= 0) pct = offset;
  else if (rating < (soft - offset) / k) pct = offset + k * rating;
  else {
    const e = rating - (soft - offset) / k;
    const den = e + (f.datafloat03 || 0);
    const scale = den > 0 ? Math.cos(e / den * Math.PI / 2) : 1;
    pct = soft + k * e * scale;
  }
  return Math.max(0, Math.min(pct / 100 + base, (f.dataint01 || 0) / 100));
}

/**
 * The character sheet as the game groups it. Each row: {k: label key, v: value, u: unit ('%', 's', ''), r: rating or null}.
 * Labels are [de, en, fr].
 */
export function sheet(meta, props, lvl) {
  const P = (p) => props[p] ?? meta.props[p]?.d ?? DEFAULTS[p] ?? 0;
  const F = (id) => meta.formulas[id] || FORMULAS[id];
  const rate = (rating) => {
    const [fid, base] = meta.ratings[rating] || RATINGS[rating];
    return ratingValue(F(fid), lvl, P(rating), P(base));
  };
  const mit = (resist, offset) => ratingValue(F(1234), lvl, P(42) + P(resist), P(103) + P(offset));
  const pct = (l, v, r = null, x = false) => ({ l, v: v * 100, u: '%', r, x });
  // Assault/Support Power = rating × GameFormula 1266 (client: 0.25 each)
  const f1266 = F(1266) || { datafloat0: 0.25, datafloat01: 0.25 };
  // CC duration: modifier 165 minus the CC resilience curve (GameFormula 1274 on rating 64), 0 to 2 (Bezgelor CCResilience)
  const cc = Math.min(2, Math.max(0, P(165) - ratingValue(F(1274), lvl, P(64), 0)));
  // ratings whose client formula is not identified yet: base value only, marked (x) when the rating is not 0
  const pvp = (rating, perPoint) => rating * perPoint * 50 / Math.max(lvl, 1) / 100;
  const pend = (l, base, rating) => pct(l, P(base), P(rating), P(rating) > 0);
  return {
    top: [
      { l: ['Angriffskraft', 'Assault Power', 'Puissance d’attaque'], v: P(35) * f1266.datafloat0, r: P(35), icon: 'ap' },
      { l: ['Unterstützungskraft', 'Support Power', 'Puissance de soutien'], v: P(36) * f1266.datafloat01, r: P(36), icon: 'sp' },
      { l: ['Max. Lebenspunkte', 'Max Health', 'PV maximums'], v: P(7), icon: 'hp' },
      { l: ['Max. Schild', 'Max Shield', 'Bouclier max.'], v: P(41), icon: 'ar' },
    ],
    groups: [
      { l: ['Offensiv', 'Offensive', 'Offensif'], rows: [
        pct(['Durchschlag', 'Strikethrough', 'Percée'], rate(32), P(32)),
        pct(['Kritische Trefferchance', 'Critical Hit Chance', 'Chances de coup critique'], rate(34), P(34)),
        pct(['Kritische Trefferhärte', 'Critical Hit Severity', 'Gravité des coups critiques'], rate(47), P(47)),
        pct(['Mehrfachtrefferchance', 'Multi-Hit Chance', 'Chances de coup multiple'], rate(29), P(29)),
        pct(['Mehrfachtrefferhärte', 'Multi-Hit Severity', 'Gravité des coups multiples'], rate(60), P(60)),
        pct(['Elan', 'Vigor', 'Vigueur'], rate(57), P(57)),
        pend(['Hartnäckigkeit', 'Tenacity', 'Ténacité'], 147, 168),
        pct(['Rüstungsdurchdringung', 'Armor Pierce', 'Perforation d’armure'], rate(59), P(59)),
      ] },
      { l: ['Defensiv', 'Defensive', 'Défensif'], rows: [
        pct(['Physische Schadensminderung', 'Physical Mitigation', 'Atténuation physique'], mit(26, 144), P(42) + P(26)),
        pct(['Technologische Schadensminderung', 'Technology Mitigation', 'Atténuation technologique'], mit(27, 145), P(42) + P(27)),
        pct(['Magische Schadensminderung', 'Magic Mitigation', 'Atténuation magique'], mit(28, 146), P(42) + P(28)),
        pend(['Zähigkeit', 'Toughness', 'Robustesse'], 149, 170),
        pct(['Streifschussminderung', 'Glance Mitigation', 'Atténuation des coups érafleurs'], rate(61), P(61)),
        pct(['Streifschusschance', 'Glance Chance', 'Chances de coup érafleur'], rate(58), P(58)),
        pct(['Kritische Schadensminderung', 'Critical Mitigation', 'Atténuation critique'], rate(37), P(37)),
        pct(['Ablenkchance', 'Deflect Chance', 'Chances de déviation'], rate(33), P(33)),
        pct(['Kritische Treffer ablenken', 'Deflect Critical Hit Chance', 'Chances de dévier un coup critique'], rate(43), P(43)),
      ] },
      { l: ['Schild', 'Shield', 'Bouclier'], rows: [
        { l: ['Schildkapazität', 'Shield Capacity', 'Capacité du bouclier'], v: P(41), u: '' },
        pct(['Schildschadensminderung', 'Shield Mitigation', 'Atténuation du bouclier'], P(175)),
        pct(['Schildregenerationsrate', 'Shield Regen Rate', 'Régénération du bouclier'], P(176)),
        { l: ['Schildneustartzeit', 'Shield Reboot Time', 'Délai de redémarrage du bouclier'], v: P(178) / 1000, u: 's' },
        { l: ['Schildtickzeit', 'Shield Tick Time', 'Intervalle du bouclier'], v: P(177) / 1000, u: 's' },
      ] },
      { l: ['Nutzen', 'Utility', 'Utilitaire'], rows: [
        pct(['Abklingzeitverringerung', 'Cooldown Reduction', 'Réduction du temps de recharge'], 1 - P(136)),
        pct(['Kontrolldauer', 'CC Duration', 'Durée des contrôles'], cc, P(64)),
        pct(['Lebensraub', 'Lifesteal', 'Vol de vie'], rate(25), P(25)),
        { l: ['Fokusmenge', 'Focus Pool', 'Réserve de concentration'], v: P(5), u: '' },
        // classes without focus (focus pool 0, e.g. Warrior) show 0 recovery in the game
        pct(['Fokuserneuerung', 'Focus Recovery Rate', 'Régénération de concentration'], P(5) > 0 ? rate(6) : 0, P(6)),
        pct(['Fokuskostenmodifikator', 'Focus Cost Modifier', 'Modificateur de coût de concentration'], P(135)),
        pct(['Reflexionschance', 'Reflect Chance', 'Chances de renvoi'], rate(63), P(63)),
        pend(['Reflexionsschaden', 'Reflect Damage', 'Dégâts renvoyés'], 155, 62),
        pct(['Intensität', 'Intensity', 'Intensité'], rate(56), P(56)),
        pend(['Hoffnung', 'Hope', 'Espoir'], 148, 169),
      ] },
      // PvP: 75 % / 47.5 % / 25 % without rating (+ offsets 166/167), then per point of PvP Power/Defense rating
      // 0.0056 % (power, defense) and 0.0040 % (healing) at level 50: fitted to the game's character sheet
      // (2,595 rating = 89.53 / 57.88 / 39.53 %); a soft cap at higher ratings is not known yet
      { l: ['PvP', 'PvP', 'JcJ'], rows: [
        pct(['PvP-Kraft', 'PvP Power', 'Puissance JcJ'], 0.75 + P(166) + pvp(P(48), 0.0056), P(48)),
        pct(['PvP-Heilung', 'PvP Healing', 'Soins JcJ'], 0.475 + P(166) + pvp(P(48), 0.0040), P(48)),
        pct(['PvP-Verteidigung', 'PvP Defense', 'Défense JcJ'], 0.25 + P(167) + pvp(P(49), 0.0056), P(49)),
      ] },
    ],
  };
}

// UnitProperty2 defaults the gear data may leave out (older meta.json)
const DEFAULTS = { 127: 1.5, 135: 1, 136: 1, 165: 1, 176: 0.25, 177: 500, 178: 2500, 107: 0.011, 108: 0.011 };
// GameFormula rows the gear data may leave out (older meta.json)
// Vigor and Intensity: GameFormula 1243 (checked against the game: 347 Vigor = 0.97 %, 487 Intensity = 1.36 % at level 50)
// Focus Recovery 1237 (200 = +0.04 %), Reflect Chance 1241 (200 = 1.00 %), both checked against the game
const RATINGS = { 57: [1243, 196], 56: [1243, 158], 6: [1237, 107], 63: [1241, 156] };
const FORMULAS = {
  1237: { dataint0: 0, dataint01: 100, datafloat0: 50, datafloat01: 0.0002, datafloat02: 1.5, datafloat03: 2000 },
  1241: { dataint0: 0, dataint01: 100, datafloat0: 50, datafloat01: 0.005, datafloat02: 100, datafloat03: 3000 },
  1243: { dataint0: 0, dataint01: 500, datafloat0: 50, datafloat01: 0.0028, datafloat02: 30, datafloat03: 5000 },
  1266: { datafloat0: 0.25, datafloat01: 0.25 },
  1274: { dataint0: 0, dataint01: 40, datafloat0: 50, datafloat01: 0.005, datafloat02: 25, datafloat03: 3500 },
};

// ---- saved builds (this browser only) ----
const KEY = 'bezdb.gear';
export const MAX_BUILDS = 10;

export function loadBuilds() {
  try {
    const o = JSON.parse(localStorage.getItem(KEY) || 'null');
    if (o && Array.isArray(o.builds)) return o;
  } catch { /* broken or blocked storage */ }
  return { builds: [], cur: -1 };
}
export function saveBuilds(o) {
  try { localStorage.setItem(KEY, JSON.stringify(o)); return true; } catch { return false; }
}

/** A build as a short URL-safe string (for sharing a link) and back. */
export function encodeBuild(b) {
  const s = JSON.stringify(b);
  return btoa(unescape(encodeURIComponent(s))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}
export function decodeBuild(s) {
  try {
    const t = s.replace(/-/g, '+').replace(/_/g, '/');
    return JSON.parse(decodeURIComponent(escape(atob(t))));
  } catch { return null; }
}
