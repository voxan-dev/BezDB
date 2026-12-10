// Names for the patch notes pages (#/patchnotes) in German and French. The notes are English; topic and group
// names come from this list, everything else (zones, dungeons, abilities, items …) from Datacube's own search
// index, matched by the exact English name.
import { searchData } from './data.js';

// group names as the build writes them (German) -> en/fr
export const GROUPS = {
  Hauptbereiche: { en: 'Main areas', fr: 'Domaines principaux' },
  Klassen: { en: 'Classes', fr: 'Classes' },
  Pfade: { en: 'Paths', fr: 'Voies' },
  Dungeons: { en: 'Dungeons', fr: 'Donjons' },
  Raids: { en: 'Raids', fr: 'Raids' },
  Abenteuer: { en: 'Adventures', fr: 'Aventures' },
  Expeditionen: { en: 'Expeditions', fr: 'Expéditions' },
  PvP: { en: 'PvP', fr: 'JcJ' },
  'Inhalte & Zonen': { en: 'Content & zones', fr: 'Contenu et zones' },
  'Charakter & Items': { en: 'Character & items', fr: 'Personnage et objets' },
  Wirtschaft: { en: 'Economy', fr: 'Économie' },
  Housing: { en: 'Housing', fr: 'Logement', de: 'Unterkunft' },
  Benutzeroberfläche: { en: 'User interface', fr: 'Interface' },
  Sonstiges: { en: 'Other', fr: 'Divers' },
};

// topic headings (English, from the notes) -> de/fr; game names as the German/French client spells them
const T = {
  'User Interface': ['Benutzeroberfläche', 'Interface'], Classes: ['Klassen', 'Classes'], Content: ['Inhalte', 'Contenu'],
  Items: ['Gegenstände', 'Objets'], Economy: ['Wirtschaft', 'Économie'], Housing: ['Unterkunft', 'Logement'],
  PvP: ['PvP', 'JcJ'], Dungeons: ['Dungeons', 'Donjons'], Character: ['Charakter', 'Personnage'], Paths: ['Pfade', 'Voies'],
  Adventures: ['Abenteuer', 'Aventures'], 'Installation/Launcher': ['Installation/Launcher', 'Installation/lanceur'],
  Creatures: ['Kreaturen', 'Créatures'], Tutorials: ['Tutorials', 'Didacticiels'], Expeditions: ['Expeditionen', 'Expéditions'],
  Guilds: ['Gilden', 'Guildes'], 'World Bosses': ['Weltbosse', 'Boss mondiaux'], Social: ['Soziales', 'Social'],
  'World Events': ['Weltereignisse', 'Événements mondiaux'], 'Class Abilities': ['Klassenfähigkeiten', 'Capacités de classe'],
  Communities: ['Gemeinschaften', 'Communautés'], 'Daily Login Bonus': ['Täglicher Anmeldebonus', 'Bonus de connexion quotidien'],
  'IP Authentication': ['IP-Authentifizierung', 'Authentification IP'], Lore: ['Hintergrundgeschichte', 'Histoire'],
  'Prime Instances': ['Primus-Instanzen', 'Instances Primes'],
  Warrior: ['Krieger', 'Guerrier'], Stalker: ['Meuchler', 'Rôdeur'], Esper: ['Esper', 'Esper'], Spellslinger: ['Arkanschütze', 'Arcanero'],
  Medic: ['Sanitäter', 'Toubib'], Engineer: ['Techpionier', 'Ingénieur'], Combat: ['Kampf', 'Combat'], AMPs: ['AMPs', 'AMP'],
  Soldier: ['Soldat', 'Soldat'], Settler: ['Siedler', 'Colon'], Scientist: ['Wissenschaftler', 'Scientifique'], Explorer: ['Forscher', 'Explorateur'],
  Battlegrounds: ['Schlachtfelder', 'Champs de bataille'], Warplots: ['Kriegsgebiete', 'Champs de guerre'], Arenas: ['Arenen', 'Arènes'],
  'Rune Sets': ['Runen-Sets', 'Ensembles de runes'], Contracts: ['Verträge', 'Contrats'], Quests: ['Quests', 'Quêtes'],
  Achievements: ['Erfolge', 'Hauts faits'], Challenges: ['Herausforderungen', 'Défis'], 'Public Event': ['Öffentliches Ereignis', 'Événement public'],
  Attunement: ['Einstimmung', 'Harmonisation'], Discoveries: ['Entdeckungen', 'Découvertes'],
  'Legendary and Elite Champions': ['Legendäre und Elite-Champions', 'Champions légendaires et d’élite'],
  'Holo Wardrobe': ['Holo-Garderobe', 'Holo-garde-robe'], Customization: ['Anpassung', 'Personnalisation'], Gadgets: ['Gadgets', 'Gadgets'],
  'Item Specials': ['Item-Spezialeffekte', 'Effets spéciaux d’objets'], 'Chop Shop': ['Chop Shop', 'Chop Shop'],
  Consumables: ['Verbrauchsgüter', 'Consommables'], Mounts: ['Reittiere', 'Montures'], Tradeskills: ['Berufe', 'Métiers'],
  Imbuements: ['Durchdringungen', 'Imprégnations'], 'In-Game Store': ['Ingame-Shop', 'Boutique'], Loot: ['Beute', 'Butin'],
  'Auction House/Commodity Exchange': ['Auktionshaus/Warenbörse', 'Hôtel des ventes/Bourse'], Runecrafting: ['Runenhandwerk', 'Runes'],
  'Cosmic Rewards': ['Kosmische Belohnungen', 'Récompenses cosmiques'], Decor: ['Dekor', 'Décoration'], Fabkit: ['Fabkit', 'Kit de fabrication'],
  Addons: ['Addons', 'Addons'], Localization: ['Lokalisierung', 'Localisation'], Nameplates: ['Namensschilder', 'Plaques de nom'],
  'API Changes': ['API-Änderungen', 'Changements d’API'], 'Character Creation': ['Charaktererstellung', 'Création de personnage'],
  ChatLog: ['Chat', 'Chat'], 'Combat Log': ['Kampflog', 'Journal de combat'], 'Galactic Archive': ['Galaktisches Archiv', 'Archives galactiques'],
  'Drusera Instances': ['Drusera-Instanzen', 'Instances de Drusera'], 'Exile Arkship': ['Arche der Verbannten', 'Arche des Exilés'],
  'Dominion Arkship': ['Arche des Dominion', 'Arche du Dominion'],
};
export function topicName(t, lang) {
  if (lang === 'en') return t;
  const e = T[t];
  if (e) return lang === 'de' ? e[0] : e[1];
  const d = names.get(t.toLowerCase());
  return (d && (lang === 'de' ? d.nd : d.nf)) || t;
}
export const groupName = (g, lang) => (lang === 'de' ? GROUPS[g]?.de || g : GROUPS[g]?.[lang] || g);

// English name -> best Datacube entry (zones first, then spells, items, creatures, the rest)
const PREF = ['zones', 'spells', 'items', 'creatures', 'quests', 'achievements', 'mounts', 'pets', 'decor', 'titles'];
let names = new Map();
let ready = null;
export function loadNames() {
  ready ||= searchData().then((rows) => {
    const m = new Map();
    const rank = (t) => { const i = PREF.indexOf(t); return i < 0 ? 99 : i; };
    for (const r of rows) {
      if (!r.n) continue;
      const k = r.n.toLowerCase(), o = m.get(k);
      if (!o || rank(r.t) < rank(o.t)) m.set(k, r);
    }
    names = m;
    return m;
  }).catch(() => names);
  return ready;
}
export const lookup = (n) => names.get(String(n).trim().toLowerCase());
