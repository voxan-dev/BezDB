import { app } from './state.svelte.js';

const UI = {
  search: { de: 'Suche nach Gegenständen, Kreaturen, Quests …', en: 'Search items, creatures, quests …', fr: 'Rechercher objets, créatures, quêtes …' },
  filter: { de: 'Filtern …', en: 'Filter …', fr: 'Filtrer …' },
  all: { de: 'Alle', en: 'All', fr: 'Tous' },
  reset: { de: 'Zurücksetzen', en: 'Reset', fr: 'Réinitialiser' },
  results: { de: 'Treffer', en: 'results', fr: 'résultats' },
  loading: { de: 'Lädt …', en: 'Loading …', fr: 'Chargement …' },
  notFound: { de: 'Nicht gefunden.', en: 'Not found.', fr: 'Introuvable.' },
  more: { de: 'Mehr anzeigen', en: 'Show more', fr: 'Afficher plus' },
  of: { de: 'von', en: 'of', fr: 'sur' },
  facts: { de: 'Eckdaten', en: 'Details', fr: 'Détails' },
  raw: { de: 'Alle Felder', en: 'All fields', fr: 'Tous les champs' },
  level: { de: 'Stufe', en: 'Level', fr: 'Niveau' },
  min: { de: 'min', en: 'min', fr: 'min' },
  max: { de: 'max', en: 'max', fr: 'max' },
  seen: { de: 'gesehen', en: 'seen', fr: 'vu' },
  price: { de: 'Preis', en: 'Price', fr: 'Prix' },
  amount: { de: 'Menge', en: 'Amount', fr: 'Quantité' },
  dataNote: {
    de: 'Fundorte und Beute stammen aus gesammelten Spielerdaten bis Drop 6 (2016); Namen und Texte aus dem Spielclient.',
    en: 'Locations and loot come from player-collected data up to Drop 6 (2016); names and texts from the game client.', fr: 'Les emplacements et le butin proviennent de données collectées par les joueurs jusqu’au Drop 6 (2016) ; les noms et textes viennent du client du jeu.',
  },
  footer: {
    de: 'Inoffizielles Fanprojekt. WildStar ist eine Marke von NCSOFT. Keine Verbindung zu NCSOFT oder Carbine Studios.',
    en: 'Unofficial fan project. WildStar is a trademark of NCSOFT. Not affiliated with NCSOFT or Carbine Studios.', fr: 'Projet de fan non officiel. WildStar est une marque de NCSOFT. Aucun lien avec NCSOFT ou Carbine Studios.',
  },
  tagline: { de: 'Die WildStar-Datenbank für Nexus.', en: 'The WildStar database for Nexus.', fr: 'La base de données WildStar pour Nexus.' },
  locations: { de: 'Fundorte', en: 'Locations', fr: 'Emplacements' },
  noResults: { de: 'Keine Treffer.', en: 'No results.', fr: 'Aucun résultat.' },
  sources: { de: 'Herkunft', en: 'Source', fr: 'Source' },
  showing: { de: 'Zeige', en: 'Showing', fr: 'Affichage' },
  gameId: { de: 'Spiel-ID', en: 'Game ID', fr: 'ID de jeu' },
  copied: { de: 'Kopiert', en: 'Copied', fr: 'Copié' },
  copy: { de: 'Kopieren', en: 'Copy', fr: 'Copier' },
};

export function t(key) {
  const e = UI[key];
  return e ? e[app.lang] ?? e.en : key;
}

/** Inline text in German, English or French (French falls back to English). */
export function tx(de, en, fr) {
  return app.lang === 'de' ? de : app.lang === 'fr' ? (fr ?? en) : en;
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
  return v == null ? '' : Number(v).toLocaleString({ de: 'de-DE', fr: 'fr-FR' }[app.lang] || 'en-US');
}
