// What each data type is called and which columns and filters its list shows.
//
// Column kinds: name, num, lookup (with `table` from meta.lookups), quality, fac, bool,
// text, src (item sources), flags (creature flags), ref (`ref`: the type whose list holds the name),
// enum (values from `values`), money.

export const QUALITY = {
  1: { de: 'Minderwertig', en: 'Inferior', c: 'q1' },
  2: { de: 'Durchschnittlich', en: 'Average', c: 'q2' },
  3: { de: 'Gut', en: 'Good', c: 'q3' },
  4: { de: 'Exzellent', en: 'Excellent', c: 'q4' },
  5: { de: 'Hervorragend', en: 'Superb', c: 'q5' },
  6: { de: 'Legendär', en: 'Legendary', c: 'q6' },
  7: { de: 'Artefakt', en: 'Artifact', c: 'q7' },
};

export const FACTION = {
  E: { de: 'Exil', en: 'Exile' },
  D: { de: 'Dominion', en: 'Dominion' },
  B: { de: 'Beide', en: 'Both' },
};

export const SOURCES = {
  d: { de: 'Beute', en: 'Drop' },
  v: { de: 'Händler', en: 'Vendor' },
  q: { de: 'Quest', en: 'Quest' },
  c: { de: 'Handwerk', en: 'Crafted' },
  b: { de: 'Behälter', en: 'Container' },
  h: { de: 'Herausforderung', en: 'Challenge' },
  f: { de: 'Ruf', en: 'Reputation' },
  s: { de: 'Wiederverwertung', en: 'Salvage' },
};

export const CREATURE_FLAGS = {
  v: { de: 'Händler', en: 'Vendor' },
  t: { de: 'Lehrer', en: 'Trainer' },
  r: { de: 'Selten', en: 'Rare' },
  h: { de: 'Sammelbar', en: 'Harvestable' },
  x: { de: 'Veteran', en: 'Veteran' },
  q: { de: 'Questgeber', en: 'Quest giver' },
  o: { de: 'Objekt', en: 'Object' },
};

export const RANK = {
  0: { de: 'Futter', en: 'Fodder' },
  1: { de: 'Scherge', en: 'Minion' },
  2: { de: 'Standard', en: 'Standard' },
  3: { de: 'Champion', en: 'Champion' },
  4: { de: 'Überlegen', en: 'Superior' },
  5: { de: 'Elite', en: 'Elite' },
  6: { de: 'Sonstige', en: 'Other' },
};

export const ELITE = {
  0: { de: 'Normal', en: 'Normal' },
  1: { de: 'Gruppe', en: 'Group' },
  2: { de: 'Verlies', en: 'Dungeon' },
  3: { de: 'Schlachtzug', en: 'Raid' },
  4: { de: 'Umgebung', en: 'Ambient' },
};

export const SCHOOL = {
  0: { de: 'Physisch', en: 'Physical' },
  1: { de: 'Technologie', en: 'Tech' },
  2: { de: 'Magie', en: 'Magic' },
  3: { de: 'Wahrheit', en: 'True' },
  5: { de: 'Sonstige', en: 'Other' },
};

export const CLASS_ID = {
  1: { de: 'Krieger', en: 'Warrior' },
  2: { de: 'Techpionier', en: 'Engineer' },
  3: { de: 'Esper', en: 'Esper' },
  4: { de: 'Arkanschütze', en: 'Spellslinger' },
  5: { de: 'Meuchler', en: 'Stalker' },
  7: { de: 'Sanitäter', en: 'Medic' },
  14: { de: 'Spieler', en: 'Player' },
  36: { de: 'Krieger', en: 'Warrior' },
  37: { de: 'Techpionier', en: 'Engineer' },
  38: { de: 'Esper', en: 'Esper' },
  39: { de: 'Sanitäter', en: 'Medic' },
  40: { de: 'Kreatur', en: 'Creature' },
};

export const CONTRACT_TYPE = { 1: { de: 'PvE', en: 'PvE' }, 2: { de: 'PvP', en: 'PvP' } };
export const CONTRACT_QUALITY = { 1: { de: 'Gut', en: 'Good' }, 2: { de: 'Exzellent', en: 'Excellent' }, 3: { de: 'Hervorragend', en: 'Superb' }, 4: { de: 'Legendär', en: 'Legendary' } };
export const CURRENCY = { 1: { de: 'Credits', en: 'Credits' }, 2: { de: 'Renown', en: 'Renown' } };
export const DATACUBE_TYPE = { 0: { de: 'Datenwürfel', en: 'Datacube' }, 1: { de: 'Chronik', en: 'Chronicle' }, 2: { de: 'Journal', en: 'Journal' } };
export const QUEST_KIND = { contract: { de: 'Vertrag', en: 'Contract' }, imbue: { de: 'Erweiterung', en: 'Imbuement' }, path: { de: 'Pfad', en: 'Path' } };

export const GROUPS = [
  { key: 'database', de: 'Datenbank', en: 'Database' },
  { key: 'housing', de: 'Unterkunft', en: 'Housing' },
  { key: 'tools', de: 'Werkzeuge', en: 'Tools' },
];

const N = { k: 'n', kind: 'name' };
const ID = { k: 'id', kind: 'num', de: 'ID', en: 'ID', hidden: true };

export const TYPES = {
  items: {
    group: 'database', de: 'Gegenstände', en: 'Items', one: { de: 'Gegenstand', en: 'Item' }, icon: true,
    cols: [N,
      { k: 'fam', kind: 'lookup', table: 'item_families', de: 'Familie', en: 'Family', filter: true },
      { k: 'cat', kind: 'lookup', table: 'item_categories', de: 'Kategorie', en: 'Category', filter: true },
      { k: 'slot', kind: 'lookup', table: 'item_slots', de: 'Platz', en: 'Slot', filter: true },
      { k: 'typ', kind: 'lookup', table: 'item_types', de: 'Typ', en: 'Type', filter: true, hidden: true },
      { k: 'lvl', kind: 'num', de: 'Stufe', en: 'Level', range: true },
      { k: 'ilvl', kind: 'num', de: 'Gegenstandsstufe', en: 'Item level', short: { de: 'GS', en: 'iLvl' }, range: true },
      { k: 'src', kind: 'src', de: 'Herkunft', en: 'Source', filter: true },
      { k: 'q', kind: 'quality', de: 'Qualität', en: 'Quality', filter: true, hidden: true },
    ],
    sort: ['ilvl', -1],
  },
  creatures: {
    group: 'database', de: 'Kreaturen & Objekte', en: 'Creatures & objects', one: { de: 'Kreatur', en: 'Creature' },
    cols: [N,
      { k: 'zone', kind: 'lookup', table: 'zones', de: 'Gebiet', en: 'Zone', filter: true },
      { k: 'lmax', kind: 'num', de: 'Stufe', en: 'Level', range: true, fmt: (r) => (r.lmin && r.lmin !== r.lmax ? `${r.lmin}–${r.lmax}` : r.lmax ?? '') },
      { k: 'rank', kind: 'enum', values: RANK, de: 'Rang', en: 'Rank', filter: true },
      { k: 'elite', kind: 'enum', values: ELITE, de: 'Gruppe', en: 'Group size', filter: true },
      { k: 'flags', kind: 'flags', de: 'Merkmale', en: 'Traits', filter: true },
      { k: 'drops', kind: 'num', de: 'Beute', en: 'Loot' },
    ],
    sort: ['drops', -1],
  },
  quests: {
    group: 'database', de: 'Quests', en: 'Quests', one: { de: 'Quest', en: 'Quest' },
    cols: [N,
      { k: 'zone', kind: 'lookup', table: 'zones', de: 'Gebiet', en: 'Zone', filter: true },
      { k: 'lvl', kind: 'num', de: 'Stufe', en: 'Level', range: true },
      { k: 'cat', kind: 'lookup', table: 'quest_categories', de: 'Kategorie', en: 'Category', filter: true },
      { k: 'kind', kind: 'enum', values: QUEST_KIND, de: 'Art', en: 'Kind', filter: true },
      { k: 'fac', kind: 'fac', de: 'Fraktion', en: 'Faction', filter: true },
    ],
    sort: ['lvl', 1],
  },
  contracts: {
    group: 'database', de: 'Verträge', en: 'Contracts', one: { de: 'Vertrag', en: 'Contract' },
    cols: [N,
      { k: 'ctype', kind: 'enum', values: CONTRACT_TYPE, de: 'Art', en: 'Type', filter: true },
      { k: 'quality', kind: 'enum', values: CONTRACT_QUALITY, de: 'Qualität', en: 'Quality', filter: true },
      { k: 'xp', kind: 'num', de: 'Punkte', en: 'Points' },
      { k: 'fac', kind: 'fac', de: 'Fraktion', en: 'Faction', filter: true },
    ],
    extra: 'contractRewards',
  },
  challenges: {
    group: 'database', de: 'Herausforderungen', en: 'Challenges', one: { de: 'Herausforderung', en: 'Challenge' },
    cols: [N,
      { k: 'zone', kind: 'lookup', table: 'zones', de: 'Gebiet', en: 'Zone', filter: true },
      { k: 'timed', kind: 'bool', de: 'Zeitlimit', en: 'Timed', filter: true },
      { k: 'fac', kind: 'fac', de: 'Fraktion', en: 'Faction', filter: true },
    ],
  },
  events: {
    group: 'database', de: 'Öffentliche Events', en: 'Public events', one: { de: 'Event', en: 'Event' },
    cols: [N,
      { k: 'zone', kind: 'lookup', table: 'zones', de: 'Gebiet', en: 'Zone', filter: true },
      { k: 'fac', kind: 'fac', de: 'Fraktion', en: 'Faction', filter: true },
    ],
  },
  episodes: {
    group: 'database', de: 'Pfad-Episoden', en: 'Path episodes', one: { de: 'Pfad-Episode', en: 'Path episode' },
    cols: [N,
      { k: 'path', kind: 'lookup', table: 'player_paths', de: 'Pfad', en: 'Path', filter: true },
      { k: 'zone', kind: 'text', de: 'Gebiet', en: 'Zone' },
      { k: 'fac', kind: 'fac', de: 'Fraktion', en: 'Faction', filter: true },
    ],
  },
  missions: {
    group: 'database', de: 'Pfad-Missionen', en: 'Path missions', one: { de: 'Pfad-Mission', en: 'Path mission' },
    cols: [N,
      { k: 'path', kind: 'lookup', table: 'player_paths', de: 'Pfad', en: 'Path', filter: true },
      { k: 'zone', kind: 'lookup', table: 'zones', de: 'Gebiet', en: 'Zone', filter: true },
      { k: 'xp', kind: 'num', de: 'EP', en: 'XP' },
      { k: 'fac', kind: 'fac', de: 'Fraktion', en: 'Faction', filter: true },
    ],
  },
  spells: {
    group: 'database', de: 'Zauber', en: 'Spells', one: { de: 'Zauber', en: 'Spell' }, icon: true,
    cols: [N,
      { k: 'cls', kind: 'enum', values: CLASS_ID, de: 'Klasse', en: 'Class', filter: true },
      { k: 'tier', kind: 'num', de: 'Rang', en: 'Tier' },
      { k: 'cast', kind: 'text', de: 'Wirken', en: 'Cast' },
      { k: 'school', kind: 'enum', values: SCHOOL, de: 'Schule', en: 'School', filter: true },
    ],
  },
  schematics: {
    group: 'database', de: 'Baupläne', en: 'Schematics', one: { de: 'Bauplan', en: 'Schematic' }, icon: true,
    cols: [N,
      { k: 'skill', kind: 'lookup', table: 'tradeskills', de: 'Beruf', en: 'Tradeskill', filter: true },
      { k: 'tier', kind: 'num', de: 'Stufe', en: 'Tier', range: true },
      { k: 'q', kind: 'quality', de: 'Qualität', en: 'Quality', filter: true, hidden: true },
    ],
  },
  achievements: {
    group: 'database', de: 'Erfolge', en: 'Achievements', one: { de: 'Erfolg', en: 'Achievement' },
    cols: [N,
      { k: 'grp', kind: 'lookup', table: 'achievement_groups', de: 'Gruppe', en: 'Group', filter: true },
      { k: 'pts', kind: 'num', de: 'Punkte', en: 'Points' },
      { k: 'guild', kind: 'bool', de: 'Gilde', en: 'Guild', filter: true },
      { k: 'fac', kind: 'fac', de: 'Fraktion', en: 'Faction', filter: true },
    ],
  },
  datacubes: {
    group: 'database', de: 'Datenwürfel & Bücher', en: 'Datacubes & books', one: { de: 'Datenwürfel', en: 'Datacube' },
    cols: [N,
      { k: 'dtype', kind: 'enum', values: DATACUBE_TYPE, de: 'Art', en: 'Type', filter: true },
      { k: 'vol', kind: 'text', de: 'Band', en: 'Volume' },
    ],
  },
  titles: {
    group: 'database', de: 'Titel', en: 'Titles', one: { de: 'Titel', en: 'Title' },
    cols: [N, { k: 'grp', kind: 'text', de: 'Gruppe', en: 'Group', filter: true }, { k: 'fac', kind: 'fac', de: 'Fraktion', en: 'Faction', filter: true }],
  },
  dyes: {
    group: 'database', de: 'Kostümfarben', en: 'Costume dyes', one: { de: 'Farbe', en: 'Dye' },
    cols: [N, { k: 'ramp', kind: 'num', de: 'Farbverlauf', en: 'Ramp' }],
  },
  factions: {
    group: 'database', de: 'Fraktionen', en: 'Factions', one: { de: 'Fraktion', en: 'Faction' },
    cols: [N, { k: 'parent', kind: 'text', de: 'Übergeordnet', en: 'Parent', filter: true }, { k: 'fac', kind: 'fac', de: 'Seite', en: 'Side', filter: true }],
  },
  currencies: {
    group: 'database', de: 'Währungen', en: 'Currencies', one: { de: 'Währung', en: 'Currency' }, icon: true,
    cols: [N],
  },
  zones: {
    group: 'database', de: 'Gebiete', en: 'Zones', one: { de: 'Gebiet', en: 'Zone' },
    cols: [N,
      { k: 'dungeon', kind: 'bool', de: 'Verlies', en: 'Dungeon', filter: true },
      { k: 'adventure', kind: 'bool', de: 'Abenteuer', en: 'Adventure', filter: true },
      { k: 'pvp', kind: 'bool', de: 'PvP', en: 'PvP', filter: true },
      { k: 'cre', kind: 'num', de: 'Kreaturen', en: 'Creatures' },
      { k: 'qst', kind: 'num', de: 'Quests', en: 'Quests' },
    ],
    sort: ['cre', -1],
  },
  pets: { group: 'database', de: 'Begleiter', en: 'Pets', one: { de: 'Begleiter', en: 'Pet' }, icon: true, cols: [N] },
  mounts: { group: 'database', de: 'Reittiere', en: 'Mounts', one: { de: 'Reittier', en: 'Mount' }, icon: true, cols: [N] },
  flairs: { group: 'database', de: 'Verzierungen', en: 'Flairs', one: { de: 'Verzierung', en: 'Flair' }, icon: true, cols: [N] },
  decor: {
    group: 'housing', de: 'Dekor', en: 'Decor', one: { de: 'Dekor', en: 'Decor' }, icon: true, grid: true,
    cols: [N,
      { k: 'dtype', kind: 'lookup', table: 'housing_decor_types', de: 'Art', en: 'Type', filter: true },
      { k: 'cost', kind: 'money', cur: 'cur', de: 'Preis', en: 'Price' },
    ],
  },
  enhancements: {
    group: 'housing', de: 'Erweiterungen', en: 'Enhancements', one: { de: 'Erweiterung', en: 'Enhancement' }, icon: true, grid: true,
    cols: [N, { k: 'etype', kind: 'enum', values: { 1: { de: 'Grundstück', en: 'Plot' }, 2: { de: 'Ausbau', en: 'Upgrade' }, 43: { de: 'Garten', en: 'Garden' }, 44: { de: 'Sonstiges', en: 'Misc' } }, de: 'Art', en: 'Type', filter: true }],
  },
  skies: {
    group: 'housing', de: 'Himmel', en: 'Skies', one: { de: 'Himmel', en: 'Sky' },
    cols: [N, { k: 'cost', kind: 'money', cur: 'cur', de: 'Preis', en: 'Price' }],
  },
};

export const TOOLS = {
  customizer: { group: 'tools', de: 'Charakter-Customizer', en: 'Character customizer' },
  allmounts: { group: 'database', de: 'Alle Reittiere (3D)', en: 'All mounts (3D)' },
};

/** Item list shows these links in the home grid next to the main entry. */
export const HOME_LINKS = {
  items: [{ de: 'Endgame-Beute', en: 'Endgame loot', q: 'ilvl=60-' }],
};
