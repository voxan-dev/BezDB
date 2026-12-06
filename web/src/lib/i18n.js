import { app } from './state.svelte.js';

const UI = {
  search: { de: 'Suche nach Gegenständen, Kreaturen, Quests …', en: 'Search items, creatures, quests …' },
  filter: { de: 'Filtern …', en: 'Filter …' },
  all: { de: 'Alle', en: 'All' },
  reset: { de: 'Zurücksetzen', en: 'Reset' },
  results: { de: 'Treffer', en: 'results' },
  loading: { de: 'Lädt …', en: 'Loading …' },
  notFound: { de: 'Nicht gefunden.', en: 'Not found.' },
  more: { de: 'Mehr anzeigen', en: 'Show more' },
  of: { de: 'von', en: 'of' },
  facts: { de: 'Eckdaten', en: 'Details' },
  raw: { de: 'Alle Felder', en: 'All fields' },
  level: { de: 'Stufe', en: 'Level' },
  min: { de: 'min', en: 'min' },
  max: { de: 'max', en: 'max' },
  seen: { de: 'gesehen', en: 'seen' },
  price: { de: 'Preis', en: 'Price' },
  amount: { de: 'Menge', en: 'Amount' },
  dataNote: {
    de: 'Fundorte und Beute stammen aus gesammelten Spielerdaten bis Drop 6 (2016); Namen und Texte aus dem Spielclient.',
    en: 'Locations and loot come from player-collected data up to Drop 6 (2016); names and texts from the game client.',
  },
  footer: {
    de: 'Inoffizielles Fanprojekt. WildStar ist eine Marke von NCSOFT. Keine Verbindung zu NCSOFT oder Carbine Studios.',
    en: 'Unofficial fan project. WildStar is a trademark of NCSOFT. Not affiliated with NCSOFT or Carbine Studios.',
  },
  tagline: { de: 'Die WildStar-Datenbank für Nexus.', en: 'The WildStar database for Nexus.' },
  locations: { de: 'Fundorte', en: 'Locations' },
  noResults: { de: 'Keine Treffer.', en: 'No results.' },
  sources: { de: 'Herkunft', en: 'Source' },
  showing: { de: 'Zeige', en: 'Showing' },
  gameId: { de: 'Spiel-ID', en: 'Game ID' },
  copied: { de: 'Kopiert', en: 'Copied' },
  copy: { de: 'Kopieren', en: 'Copy' },
};

export function t(key) {
  const e = UI[key];
  return e ? e[app.lang] : key;
}

/** Label object {de, en} in the current language. */
export function L(o) {
  if (!o) return '';
  if (typeof o === 'string') return o;
  return o[app.lang] ?? o.en ?? o.de ?? '';
}

/** Credits as platinum/gold/silver/copper. */
export function money(v) {
  if (v == null) return '';
  const parts = [];
  const units = [['p', 1000000], ['g', 10000], ['s', 100], ['c', 1]];
  let rest = v;
  for (const [u, n] of units) {
    const k = Math.floor(rest / n);
    rest %= n;
    if (k) parts.push({ u, k });
  }
  return parts.length ? parts : [{ u: 'c', k: 0 }];
}

export function num(v) {
  return v == null ? '' : Number(v).toLocaleString(app.lang === 'de' ? 'de-DE' : 'en-US');
}
