// What each data type is called and which columns and filters its list shows.
//
// Column kinds: name, num, lookup (with `table` from meta.lookups), quality, fac, bool,
// text, src (item sources), flags (creature flags), ref (`ref`: the type whose list holds the name),
// enum (values from `values`), money.

export const QUALITY = {
  1: { de: 'Minderwertig', en: 'Inferior', fr: 'Inférieur', c: 'q1' },
  2: { de: 'Durchschnittlich', en: 'Average', fr: 'Moyen', c: 'q2' },
  3: { de: 'Gut', en: 'Good', fr: 'Bon', c: 'q3' },
  4: { de: 'Exzellent', en: 'Excellent', fr: 'Excellent', c: 'q4' },
  5: { de: 'Hervorragend', en: 'Superb', fr: 'Superbe', c: 'q5' },
  6: { de: 'Legendär', en: 'Legendary', fr: 'Légendaire', c: 'q6' },
  7: { de: 'Artefakt', en: 'Artifact', fr: 'Artefact', c: 'q7' },
};

export const FACTION = {
  E: { de: 'Exil', en: 'Exile', fr: 'Exilés' },
  D: { de: 'Dominion', en: 'Dominion', fr: 'Dominion' },
  B: { de: 'Beide', en: 'Both', fr: 'Les deux' },
};

export const SOURCES = {
  d: { de: 'Beute', en: 'Drop', fr: 'Butin' },
  v: { de: 'Händler', en: 'Vendor', fr: 'Marchand' },
  q: { de: 'Quest', en: 'Quest', fr: 'Quête' },
  c: { de: 'Handwerk', en: 'Crafted', fr: 'Fabriqué' },
  b: { de: 'Behälter', en: 'Container', fr: 'Conteneur' },
  h: { de: 'Herausforderung', en: 'Challenge', fr: 'Défi' },
  f: { de: 'Ruf', en: 'Reputation', fr: 'Réputation' },
  s: { de: 'Wiederverwertung', en: 'Salvage', fr: 'Récupération' },
};

export const CREATURE_FLAGS = {
  v: { de: 'Händler', en: 'Vendor', fr: 'Marchand' },
  t: { de: 'Lehrer', en: 'Trainer', fr: 'Entraîneur' },
  r: { de: 'Selten', en: 'Rare', fr: 'Rare' },
  h: { de: 'Sammelbar', en: 'Harvestable', fr: 'Récoltable' },
  x: { de: 'Veteran', en: 'Veteran', fr: 'Vétéran' },
  q: { de: 'Questgeber', en: 'Quest giver', fr: 'Donneur de quête' },
  o: { de: 'Objekt', en: 'Object', fr: 'Objet' },
};

export const RANK = {
  0: { de: 'Futter', en: 'Fodder', fr: 'Chair à canon' },
  1: { de: 'Scherge', en: 'Minion', fr: 'Sbire' },
  2: { de: 'Standard', en: 'Standard', fr: 'Standard' },
  3: { de: 'Champion', en: 'Champion', fr: 'Champion' },
  4: { de: 'Überlegen', en: 'Superior', fr: 'Supérieur' },
  5: { de: 'Elite', en: 'Elite', fr: 'Élite' },
  6: { de: 'Sonstige', en: 'Other', fr: 'Autre' },
};

export const ELITE = {
  0: { de: 'Normal', en: 'Normal', fr: 'Normal' },
  1: { de: 'Gruppe', en: 'Group', fr: 'Groupe' },
  2: { de: 'Verlies', en: 'Dungeon', fr: 'Donjon' },
  3: { de: 'Schlachtzug', en: 'Raid', fr: 'Raid' },
  4: { de: 'Umgebung', en: 'Ambient', fr: 'Ambiant' },
};

export const SCHOOL = {
  0: { de: 'Physisch', en: 'Physical', fr: 'Physique' },
  1: { de: 'Technologie', en: 'Tech', fr: 'Technologie' },
  2: { de: 'Magie', en: 'Magic', fr: 'Magie' },
  3: { de: 'Wahrheit', en: 'True', fr: 'Oui' },
  5: { de: 'Sonstige', en: 'Other', fr: 'Autre' },
};

export const CLASS_ID = {
  1: { de: 'Krieger', en: 'Warrior', fr: 'Guerrier' },
  2: { de: 'Techpionier', en: 'Engineer', fr: 'Ingénieur' },
  3: { de: 'Esper', en: 'Esper', fr: 'Esper' },
  4: { de: 'Arkanschütze', en: 'Spellslinger', fr: 'Arcanero' },
  5: { de: 'Meuchler', en: 'Stalker', fr: 'Rôdeur' },
  7: { de: 'Sanitäter', en: 'Medic', fr: 'Toubib' },
  14: { de: 'Spieler', en: 'Player', fr: 'Joueur' },
  36: { de: 'Krieger', en: 'Warrior', fr: 'Guerrier' },
  37: { de: 'Techpionier', en: 'Engineer', fr: 'Ingénieur' },
  38: { de: 'Esper', en: 'Esper', fr: 'Esper' },
  39: { de: 'Sanitäter', en: 'Medic', fr: 'Toubib' },
  40: { de: 'Kreatur', en: 'Creature', fr: 'Créature' },
};

export const CONTRACT_TYPE = { 1: { de: 'PvE', en: 'PvE', fr: 'JcE' }, 2: { de: 'PvP', en: 'PvP', fr: 'JcJ' } };
export const CONTRACT_QUALITY = { 1: { de: 'Gut', en: 'Good', fr: 'Bon' }, 2: { de: 'Exzellent', en: 'Excellent', fr: 'Excellent' }, 3: { de: 'Hervorragend', en: 'Superb', fr: 'Superbe' }, 4: { de: 'Legendär', en: 'Legendary', fr: 'Légendaire' } };
export const CURRENCY = { 1: { de: 'Credits', en: 'Credits', fr: 'Crédits' }, 2: { de: 'Renown', en: 'Renown', fr: 'Renommée' } };
export const DATACUBE_TYPE = { 0: { de: 'Datenwürfel', en: 'Datacube', fr: 'Datacube' }, 1: { de: 'Chronik', en: 'Chronicle', fr: 'Chronique' }, 2: { de: 'Journal', en: 'Journal', fr: 'Journal' } };
export const QUEST_KIND = { contract: { de: 'Vertrag', en: 'Contract', fr: 'Contrat' }, imbue: { de: 'Erweiterung', en: 'Imbuement', fr: 'Imprégnation' }, path: { de: 'Pfad', en: 'Path', fr: 'Voie' } };

export const GROUPS = [
  { key: 'database', de: 'Datenbank', en: 'Database', fr: 'Base de données' },
  { key: 'housing', de: 'Unterkunft', en: 'Housing', fr: 'Logement' },
  { key: 'tools', de: 'Werkzeuge', en: 'Tools', fr: 'Outils' },
];

const N = { k: 'n', kind: 'name' };
const ID = { k: 'id', kind: 'num', de: 'ID', en: 'ID', fr: 'ID', hidden: true };

export const TYPES = {
  items: {
    group: 'database', de: 'Gegenstände', en: 'Items', fr: 'Objets', one: { de: 'Gegenstand', en: 'Item', fr: 'Objet' }, icon: true,
    cols: [N,
      { k: 'fam', kind: 'lookup', table: 'item_families', de: 'Familie', en: 'Family', fr: 'Famille', filter: true },
      { k: 'cat', kind: 'lookup', table: 'item_categories', de: 'Kategorie', en: 'Category', fr: 'Catégorie', filter: true },
      { k: 'slot', kind: 'lookup', table: 'item_slots', de: 'Platz', en: 'Slot', fr: 'Emplacement', filter: true },
      { k: 'typ', kind: 'lookup', table: 'item_types', de: 'Typ', en: 'Type', fr: 'Type', filter: true, hidden: true },
      { k: 'lvl', kind: 'num', de: 'Stufe', en: 'Level', fr: 'Niveau', range: true },
      { k: 'ilvl', kind: 'num', de: 'Gegenstandsstufe', en: 'Item level', fr: 'Niveau d’objet', short: { de: 'GS', en: 'iLvl', fr: 'NivO' }, range: true },
      { k: 'src', kind: 'src', de: 'Herkunft', en: 'Source', fr: 'Source', filter: true },
      { k: 'q', kind: 'quality', de: 'Qualität', en: 'Quality', fr: 'Qualité', filter: true, hidden: true },
    ],
    sort: ['ilvl', -1],
  },
  creatures: {
    group: 'database', de: 'Kreaturen & Objekte', en: 'Creatures & objects', fr: 'Créatures et objets', one: { de: 'Kreatur', en: 'Creature', fr: 'Créature' },
    cols: [N,
      { k: 'zone', kind: 'lookup', table: 'zones', de: 'Gebiet', en: 'Zone', fr: 'Zone', filter: true },
      { k: 'lmax', kind: 'num', de: 'Stufe', en: 'Level', fr: 'Niveau', range: true, fmt: (r) => (r.lmin && r.lmin !== r.lmax ? `${r.lmin}–${r.lmax}` : r.lmax ?? '') },
      { k: 'rank', kind: 'enum', values: RANK, de: 'Rang', en: 'Rank', fr: 'Rang', filter: true },
      { k: 'elite', kind: 'enum', values: ELITE, de: 'Gruppe', en: 'Group size', fr: 'Taille du groupe', filter: true },
      { k: 'flags', kind: 'flags', de: 'Merkmale', en: 'Traits', fr: 'Traits', filter: true },
      { k: 'drops', kind: 'num', de: 'Beute', en: 'Loot', fr: 'Butin' },
    ],
    sort: ['drops', -1],
  },
  quests: {
    group: 'database', de: 'Quests', en: 'Quests', fr: 'Quêtes', one: { de: 'Quest', en: 'Quest', fr: 'Quête' },
    cols: [N,
      { k: 'zone', kind: 'lookup', table: 'zones', de: 'Gebiet', en: 'Zone', fr: 'Zone', filter: true },
      { k: 'lvl', kind: 'num', de: 'Stufe', en: 'Level', fr: 'Niveau', range: true },
      { k: 'cat', kind: 'lookup', table: 'quest_categories', de: 'Kategorie', en: 'Category', fr: 'Catégorie', filter: true },
      { k: 'kind', kind: 'enum', values: QUEST_KIND, de: 'Art', en: 'Kind', fr: 'Genre', filter: true },
      { k: 'fac', kind: 'fac', de: 'Fraktion', en: 'Faction', fr: 'Faction', filter: true },
    ],
    sort: ['lvl', 1],
  },
  contracts: {
    group: 'database', de: 'Verträge', en: 'Contracts', fr: 'Contrats', one: { de: 'Vertrag', en: 'Contract', fr: 'Contrat' },
    cols: [N,
      { k: 'ctype', kind: 'enum', values: CONTRACT_TYPE, de: 'Art', en: 'Type', fr: 'Type', filter: true },
      { k: 'quality', kind: 'enum', values: CONTRACT_QUALITY, de: 'Qualität', en: 'Quality', fr: 'Qualité', filter: true },
      { k: 'xp', kind: 'num', de: 'Punkte', en: 'Points', fr: 'Points' },
      { k: 'fac', kind: 'fac', de: 'Fraktion', en: 'Faction', fr: 'Faction', filter: true },
    ],
    extra: 'contractRewards',
  },
  challenges: {
    group: 'database', de: 'Herausforderungen', en: 'Challenges', fr: 'Défis', one: { de: 'Herausforderung', en: 'Challenge', fr: 'Défi' },
    cols: [N,
      { k: 'zone', kind: 'lookup', table: 'zones', de: 'Gebiet', en: 'Zone', fr: 'Zone', filter: true },
      { k: 'timed', kind: 'bool', de: 'Zeitlimit', en: 'Timed', fr: 'Chronométré', filter: true },
      { k: 'fac', kind: 'fac', de: 'Fraktion', en: 'Faction', fr: 'Faction', filter: true },
    ],
  },
  events: {
    group: 'database', de: 'Öffentliche Events', en: 'Public events', fr: 'Événements publics', one: { de: 'Event', en: 'Event', fr: 'Événement' },
    cols: [N,
      { k: 'zone', kind: 'lookup', table: 'zones', de: 'Gebiet', en: 'Zone', fr: 'Zone', filter: true },
      { k: 'fac', kind: 'fac', de: 'Fraktion', en: 'Faction', fr: 'Faction', filter: true },
    ],
  },
  episodes: {
    group: 'database', de: 'Pfad-Episoden', en: 'Path episodes', fr: 'Épisodes de voie', one: { de: 'Pfad-Episode', en: 'Path episode', fr: 'Épisode de voie' },
    cols: [N,
      { k: 'path', kind: 'lookup', table: 'player_paths', de: 'Pfad', en: 'Path', fr: 'Voie', filter: true },
      { k: 'zone', kind: 'text', de: 'Gebiet', en: 'Zone', fr: 'Zone' },
      { k: 'fac', kind: 'fac', de: 'Fraktion', en: 'Faction', fr: 'Faction', filter: true },
    ],
  },
  missions: {
    group: 'database', de: 'Pfad-Missionen', en: 'Path missions', fr: 'Missions de voie', one: { de: 'Pfad-Mission', en: 'Path mission', fr: 'Mission de voie' },
    cols: [N,
      { k: 'path', kind: 'lookup', table: 'player_paths', de: 'Pfad', en: 'Path', fr: 'Voie', filter: true },
      { k: 'zone', kind: 'lookup', table: 'zones', de: 'Gebiet', en: 'Zone', fr: 'Zone', filter: true },
      { k: 'xp', kind: 'num', de: 'EP', en: 'XP', fr: 'XP' },
      { k: 'fac', kind: 'fac', de: 'Fraktion', en: 'Faction', fr: 'Faction', filter: true },
    ],
  },
  spells: {
    group: 'database', de: 'Zauber', en: 'Spells', fr: 'Sorts', one: { de: 'Zauber', en: 'Spell', fr: 'Sort' }, icon: true,
    cols: [N,
      { k: 'cls', kind: 'enum', values: CLASS_ID, de: 'Klasse', en: 'Class', fr: 'Classe', filter: true },
      { k: 'tier', kind: 'num', de: 'Rang', en: 'Tier', fr: 'Palier' },
      { k: 'cast', kind: 'text', de: 'Wirken', en: 'Cast', fr: 'Incantation' },
      { k: 'school', kind: 'enum', values: SCHOOL, de: 'Schule', en: 'School', fr: 'École', filter: true },
    ],
  },
  schematics: {
    group: 'database', de: 'Baupläne', en: 'Schematics', fr: 'Schémas', one: { de: 'Bauplan', en: 'Schematic', fr: 'Schéma' }, icon: true,
    cols: [N,
      { k: 'skill', kind: 'lookup', table: 'tradeskills', de: 'Beruf', en: 'Tradeskill', fr: 'Métier', filter: true },
      { k: 'tier', kind: 'num', de: 'Stufe', en: 'Tier', fr: 'Palier', range: true },
      { k: 'q', kind: 'quality', de: 'Qualität', en: 'Quality', fr: 'Qualité', filter: true, hidden: true },
    ],
  },
  achievements: {
    group: 'database', de: 'Erfolge', en: 'Achievements', fr: 'Hauts faits', one: { de: 'Erfolg', en: 'Achievement', fr: 'Haut fait' },
    cols: [N,
      { k: 'grp', kind: 'lookup', table: 'achievement_groups', de: 'Gruppe', en: 'Group', fr: 'Groupe', filter: true },
      { k: 'pts', kind: 'num', de: 'Punkte', en: 'Points', fr: 'Points' },
      { k: 'guild', kind: 'bool', de: 'Gilde', en: 'Guild', fr: 'Guilde', filter: true },
      { k: 'fac', kind: 'fac', de: 'Fraktion', en: 'Faction', fr: 'Faction', filter: true },
    ],
  },
  datacubes: {
    group: 'database', de: 'Datenwürfel & Bücher', en: 'Datacubes & books', fr: 'Datacubes et livres', one: { de: 'Datenwürfel', en: 'Datacube', fr: 'Datacube' },
    cols: [N,
      { k: 'dtype', kind: 'enum', values: DATACUBE_TYPE, de: 'Art', en: 'Type', fr: 'Type', filter: true },
      { k: 'vol', kind: 'text', de: 'Band', en: 'Volume', fr: 'Volume' },
    ],
  },
  titles: {
    group: 'database', de: 'Titel', en: 'Titles', fr: 'Titres', one: { de: 'Titel', en: 'Title', fr: 'Titre' },
    cols: [N, { k: 'grp', kind: 'text', de: 'Gruppe', en: 'Group', fr: 'Groupe', filter: true }, { k: 'fac', kind: 'fac', de: 'Fraktion', en: 'Faction', fr: 'Faction', filter: true }],
  },
  dyes: {
    group: 'database', de: 'Kostümfarben', en: 'Costume dyes', fr: 'Teintures de costume', one: { de: 'Farbe', en: 'Dye', fr: 'Teinture' },
    cols: [N, { k: 'ramp', kind: 'num', de: 'Farbverlauf', en: 'Ramp', fr: 'Dégradé' }],
  },
  factions: {
    group: 'database', de: 'Fraktionen', en: 'Factions', fr: 'Factions', one: { de: 'Fraktion', en: 'Faction', fr: 'Faction' },
    cols: [N, { k: 'parent', kind: 'text', de: 'Übergeordnet', en: 'Parent', fr: 'Parent', filter: true }, { k: 'fac', kind: 'fac', de: 'Seite', en: 'Side', fr: 'Camp', filter: true }],
  },
  currencies: {
    group: 'database', de: 'Währungen', en: 'Currencies', fr: 'Monnaies', one: { de: 'Währung', en: 'Currency', fr: 'Monnaie' }, icon: true,
    cols: [N],
  },
  zones: {
    group: 'database', de: 'Gebiete', en: 'Zones', fr: 'Zones', one: { de: 'Gebiet', en: 'Zone', fr: 'Zone' },
    cols: [N,
      { k: 'dungeon', kind: 'bool', de: 'Verlies', en: 'Dungeon', fr: 'Donjon', filter: true },
      { k: 'adventure', kind: 'bool', de: 'Abenteuer', en: 'Adventure', fr: 'Aventure', filter: true },
      { k: 'pvp', kind: 'bool', de: 'PvP', en: 'PvP', fr: 'JcJ', filter: true },
      { k: 'cre', kind: 'num', de: 'Kreaturen', en: 'Creatures', fr: 'Créatures' },
      { k: 'qst', kind: 'num', de: 'Quests', en: 'Quests', fr: 'Quêtes' },
    ],
    sort: ['cre', -1],
  },
  pets: { group: 'database', de: 'Begleiter', en: 'Pets', fr: 'Familiers', one: { de: 'Begleiter', en: 'Pet', fr: 'Familier' }, icon: true, cols: [N] },
  mounts: { group: 'database', de: 'Reittiere', en: 'Mounts', fr: 'Montures', one: { de: 'Reittier', en: 'Mount', fr: 'Monture' }, icon: true, cols: [N] },
  flairs: { group: 'database', de: 'Verzierungen', en: 'Flairs', fr: 'Fioritures', one: { de: 'Verzierung', en: 'Flair', fr: 'Fioriture' }, icon: true, cols: [N] },
  decor: {
    group: 'housing', de: 'Dekor', en: 'Decor', fr: 'Décoration', one: { de: 'Dekor', en: 'Decor', fr: 'Décoration' }, icon: true, grid: true,
    cols: [N,
      { k: 'dtype', kind: 'lookup', table: 'housing_decor_types', de: 'Art', en: 'Type', fr: 'Type', filter: true },
      { k: 'cost', kind: 'money', cur: 'cur', de: 'Preis', en: 'Price', fr: 'Prix' },
    ],
  },
  enhancements: {
    group: 'housing', de: 'Erweiterungen', en: 'Enhancements', fr: 'Améliorations', one: { de: 'Erweiterung', en: 'Enhancement', fr: 'Amélioration' }, icon: true, grid: true,
    cols: [N, { k: 'etype', kind: 'enum', values: { 1: { de: 'Grundstück', en: 'Plot', fr: 'Parcelle' }, 2: { de: 'Ausbau', en: 'Upgrade', fr: 'Amélioration' }, 43: { de: 'Garten', en: 'Garden', fr: 'Jardin' }, 44: { de: 'Sonstiges', en: 'Misc', fr: 'Divers' } }, de: 'Art', en: 'Type', fr: 'Type', filter: true }],
  },
  skies: {
    group: 'housing', de: 'Himmel', en: 'Skies', fr: 'Ciels', one: { de: 'Himmel', en: 'Sky', fr: 'Ciel' },
    cols: [N, { k: 'cost', kind: 'money', cur: 'cur', de: 'Preis', en: 'Price', fr: 'Prix' }],
  },
};

export const TOOLS = {
  gear: { group: 'tools', de: 'Charakter-Ausrüster', en: 'Character equipper', fr: 'Équipement de personnage' },
  las: { group: 'tools', de: 'LAS- & AMP-Planer', en: 'LAS & AMP planner', fr: 'Planificateur LAS & AMP' },
  sets: { group: 'database', de: 'Runen-Sets', en: 'Rune sets', fr: 'Ensembles de runes' },
  customizer: { group: 'tools', de: 'Charakter-Customizer', en: 'Character customizer', fr: 'Création de personnage' },
  compare: { group: 'tools', de: 'Vergleich (Merkliste)', en: 'Compare (watch list)', fr: 'Comparaison (liste)' },
  media: { group: 'tools', de: 'Musik & Videos', en: 'Music & videos', fr: 'Musique et vidéos' },
  allmounts: { group: 'database', de: 'Alle Reittiere (3D)', en: 'All mounts (3D)', fr: 'Toutes les montures (3D)' },
  dungeons: { group: 'database', de: 'Dungeons', en: 'Dungeons', fr: 'Donjons' },
  adventures: { group: 'database', de: 'Abenteuer', en: 'Adventures', fr: 'Aventures' },
  shiphands: { group: 'database', de: 'Shiphands', en: 'Shiphands', fr: 'Missions de vaisseau' },
  raids: { group: 'database', de: 'Raids', en: 'Raids', fr: 'Raids' },
  patchnotes: { group: 'database', de: 'Patchnotes 2014–2017', en: 'Patch notes 2014–2017', fr: 'Notes de mise à jour 2014–2017' },
  credits: { group: 'database', de: 'Mitwirkende & Sprecher', en: 'Credits & voice cast', fr: 'Générique et doublage' },
};

// The database menu, in sections. Inside a section the first `pin` entries keep their order
// (instances are opened most), the rest are sorted by their name in the page language.
// `col` is the menu column. Path episodes and the 3D mount gallery are no menu entries of their own:
// they are tabs of Path missions and Mounts (VIEW_TABS); their pages and links stay as they were.
export const SECTIONS = [
  { key: 'gear', col: 0, de: 'Ausrüstung & Gegenstände', en: 'Gear & items', fr: 'Équipement et objets', keys: ['items', 'schematics', 'sets', 'dyes', 'currencies'] },
  { key: 'world', col: 0, de: 'Welt', en: 'World', fr: 'Monde', keys: ['zones', 'creatures', 'events', 'datacubes'] },
  { key: 'content', col: 1, de: 'Inhalte', en: 'Content', fr: 'Contenu', pin: 4, keys: ['dungeons', 'adventures', 'raids', 'shiphands', 'quests', 'contracts', 'challenges', 'missions'] },
  { key: 'collect', col: 2, de: 'Sammeln & Belohnungen', en: 'Collections & rewards', fr: 'Collections et récompenses', keys: ['achievements', 'titles', 'mounts', 'pets', 'flairs', 'factions'] },
  { key: 'game', col: 2, de: 'Spielmechanik & Archiv', en: 'Game mechanics & archive', fr: 'Mécanique de jeu et archives', keys: ['spells', 'patchnotes', 'credits'] },
];

/** Sections with their entries ([key, def]) in menu order for a language. */
export function sections(lang) {
  const name = (v) => v[lang] || v.en;
  return SECTIONS.map((s) => {
    const e = s.keys.map((k) => [k, TYPES[k] || TOOLS[k]]);
    const pin = s.pin || 0;
    return { ...s, entries: [...e.slice(0, pin), ...e.slice(pin).sort((a, b) => name(a[1]).localeCompare(name(b[1]), lang))] };
  });
}

/** Pages shown as tabs of one menu entry: the page key -> the tabs (key, label). */
const MISSION_TABS = [
  { k: 'missions', de: 'Missionen', en: 'Missions', fr: 'Missions' },
  { k: 'episodes', de: 'Episoden', en: 'Episodes', fr: 'Épisodes' },
];
const MOUNT_TABS = [
  { k: 'mounts', de: 'Liste', en: 'List', fr: 'Liste' },
  { k: 'allmounts', de: 'Alle in 3D', en: 'All in 3D', fr: 'Toutes en 3D' },
];
export const VIEW_TABS = { missions: MISSION_TABS, episodes: MISSION_TABS, mounts: MOUNT_TABS, allmounts: MOUNT_TABS };

/** Item list shows these links in the home grid next to the main entry. */
export const HOME_LINKS = {
  items: [{ de: 'Endgame-Beute', en: 'Endgame loot', fr: 'Butin de fin de jeu', q: 'ilvl=60-' }],
};
