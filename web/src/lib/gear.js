import { D } from './base.js';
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
export const slotItems = (k) => load(`slot-${k}.json`);
export const runeItems = () => load('runes.json');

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
  const P = (p) => props[p] ?? meta.props[p]?.d ?? 0;
  const rate = (rating) => {
    const [fid, base] = meta.ratings[rating];
    return ratingValue(meta.formulas[fid], lvl, P(rating), P(base));
  };
  const mit = (resist, offset) => ratingValue(meta.formulas[1234], lvl, P(42) + P(resist), P(103) + P(offset));
  const pct = (l, v, r = null) => ({ l, v: v * 100, u: '%', r });
  return {
    top: [
      { l: ['Angriffskraft', 'Assault Power', 'Puissance d’attaque'], v: P(35), icon: 'ap' },
      { l: ['Unterstützungskraft', 'Support Power', 'Puissance de soutien'], v: P(36), icon: 'sp' },
      { l: ['Max. Lebenspunkte', 'Max Health', 'PV maximums'], v: P(7), icon: 'hp' },
      { l: ['Rüstung', 'Armor', 'Armure'], v: P(42), icon: 'ar' },
    ],
    groups: [
      { l: ['Offensiv', 'Offensive', 'Offensif'], rows: [
        pct(['Durchschlag', 'Strikethrough', 'Percée'], rate(32), P(32)),
        pct(['Kritische Trefferchance', 'Critical Hit Chance', 'Chances de coup critique'], rate(34), P(34)),
        pct(['Kritische Trefferhärte', 'Critical Hit Severity', 'Gravité des coups critiques'], rate(47), P(47)),
        pct(['Mehrfachtrefferchance', 'Multi-Hit Chance', 'Chances de coup multiple'], rate(29), P(29)),
        pct(['Mehrfachtrefferhärte', 'Multi-Hit Severity', 'Gravité des coups multiples'], rate(60), P(60)),
        pct(['Elan', 'Vigor', 'Vigueur'], P(196), P(57)),
        pct(['Hartnäckigkeit', 'Tenacity', 'Ténacité'], P(147), P(168)),
        pct(['Rüstungsdurchdringung', 'Armor Pierce', 'Perforation d’armure'], rate(59), P(59)),
        pct(['Intensität', 'Intensity', 'Intensité'], P(158), P(56)),
      ] },
      { l: ['Defensiv', 'Defensive', 'Défensif'], rows: [
        pct(['Physische Schadensminderung', 'Physical Mitigation', 'Atténuation physique'], mit(26, 144)),
        pct(['Technologische Schadensminderung', 'Technology Mitigation', 'Atténuation technologique'], mit(27, 145)),
        pct(['Magische Schadensminderung', 'Magic Mitigation', 'Atténuation magique'], mit(28, 146)),
        pct(['Zähigkeit', 'Toughness', 'Robustesse'], P(149), P(170)),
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
        pct(['Kontrolldauer', 'CC Duration', 'Durée des contrôles'], P(165)),
        pct(['Lebensraub', 'Lifesteal', 'Vol de vie'], rate(25), P(25)),
        { l: ['Fokusmenge', 'Focus Pool', 'Réserve de concentration'], v: P(5), u: '' },
        pct(['Fokuserneuerung', 'Focus Recovery Rate', 'Régénération de concentration'], P(107), P(6)),
        pct(['Fokuskostenmodifikator', 'Focus Cost Modifier', 'Modificateur de coût de concentration'], P(135)),
        pct(['Reflexionschance', 'Reflect Chance', 'Chances de renvoi'], P(156), P(63)),
        pct(['Reflexionsschaden', 'Reflect Damage', 'Dégâts renvoyés'], P(155), P(62)),
        pct(['Hoffnung', 'Hope', 'Espoir'], P(148), P(169)),
      ] },
      { l: ['PvP', 'PvP', 'JcJ'], rows: [
        { l: ['PvP-Angriffswert', 'PvP Offense Rating', 'Indice d’attaque JcJ'], v: P(48), u: '' },
        { l: ['PvP-Verteidigungswert', 'PvP Defense Rating', 'Indice de défense JcJ'], v: P(49), u: '' },
      ] },
    ],
  };
}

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
