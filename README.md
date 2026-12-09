# Datacube

(Arbeitsname bis Dezember 2026: BezDB. Repo und interne Bezeichner heißen weiter so.)

Eine moderne WildStar-Datenbank: Gegenstände, Kreaturen, Quests, Verträge, Herausforderungen,
öffentliche Events, Pfad-Episoden und -Missionen, Zauber, Baupläne, Erfolge, Datenwürfel, Titel,
Kostümfarben, Fraktionen, Währungen, Gebiete, Begleiter, Reittiere und Verzierungen, dazu
Unterkunft (Dekor, Erweiterungen, Himmel) und ein Charakter-Customizer für die
Anpassungscodes aus dem Spiel. Deutsch und Englisch.

Die Seite ist rein statisch (Svelte + Vite). Alle Daten liegen als JSON neben der Seite und
werden im Browser gefiltert, es braucht keinen Server und keine Datenbank.

## Woher die Daten kommen

| Quelle | Was |
|---|---|
| Jabbithole-Dump (`jabbithole-data-reloaded-users-free.sql`) | Einträge, Beute, Händler, Fundorte, Questgeber, Belohnungen. Stand Drop 6 (2016). Nutzerkonten, Charaktere und Kommentare werden nicht übernommen. |
| WildStar-Client (`Patch/ClientData*.archive`) | Deutsche und englische Namen und Texte, Icons, Customizer-Optionen. |

Weder Client-Daten noch der Dump gehören ins Repo: `web/public/data` und `web/public/icons`
werden lokal erzeugt und sind in `.gitignore`.

## Daten erzeugen

Voraussetzungen: Python 3.8+ mit `numpy` und `Pillow`, ein eigener WildStar-Client, der
Jabbithole-Dump und ein Checkout von [bezgelor](https://github.com/voxan-dev/bezgelor)
(für dessen Archiv- und Tabellenwerkzeuge).

```bash
python3 pipeline/build_all.py \
  --client "D:/__01__Games/Wildstar/WildStar/Patch" \
  --jabbithole "D:/__03__Dev/jabbithole-data-reloaded-users-free/jabbithole-data-reloaded-users-free.sql" \
  --bezgelor "D:/__03__Dev/bezgelor" \
  --work /tmp/bezdb-work \
  --out web/public
```

Das dauert ein paar Minuten (Tabellen entpacken, Dump einlesen, Icons umwandeln). Der
Arbeitsordner braucht etwa 1,5 GB; bereits entpackte Schritte werden beim nächsten Lauf
übersprungen (`--fresh` erzwingt alles neu).

Die einzelnen Schritte:

| Skript | Aufgabe |
|---|---|
| `pipeline/dump2sqlite.py` | Dump zeilenweise in eine SQLite-Datei (ohne ihn je ganz zu laden). |
| `pipeline/build_data.py` | Listen, Detail-Dateien, Suchindex. Deutsche Namen direkt über die Client-IDs, sonst über den englischen Wortlaut. |
| `pipeline/build_icons.py` | Icons aus dem Client nach WebP. |
| `pipeline/build_customizer.py` | Völker, Merkmale und erlaubte Werte für den Customizer. |
| `pipeline/build_maps.py` | Gebietskarten (UI/Maps) nach WebP, für die Fundorte. |
| `pipeline/build_models.py` | Charaktermodelle (M3) und Hauttexturen für die 3D-Vorschau im Customizer. |
| `pipeline/build_objects.py` | 3D-Modelle für Reittiere, Haustiere, Dekor und Items mit Objektmodell (Waffen …), direkt aus dem Archiv. |
| `pipeline/build_tooltip.py` | Tooltip-Grafiken (Rahmen, Qualitäts-Kopf, Seltenheitsleiste) und die Überschriftenschrift aus dem Client nach `ui/`; Aufbau und Farben folgen dem Original-Addon `UI/ToolTips`. |
| `pipeline/build_mcp.py` | Kleine Index-Dateien (`mcp/`) für den Datacube-Connector, siehe [mcp-worker/README.md](mcp-worker/README.md). |
| `pipeline/wstex.py` | Liest WildStar-Texturen (`.tex`), auch das JPEG-artige Kompressionsformat. |
| `pipeline/wslang.py` | Liest die Sprachdateien (`en-US.bin`, `de-DE.bin`). |

## Seite starten und bauen

```bash
cd web
npm install
npm run dev      # http://localhost:5173
npm run build    # fertige Seite in web/dist
```

`web/dist` kann auf jeden statischen Webspace (GitHub Pages, Cloudflare Pages, nginx, …).
Die Seite nutzt Hash-Adressen (`#/items/15570`), braucht also keine Server-Regeln.

## Charakter-Codes

Ein Code ist Base64 über einen zlib-Strom aus 32-Bit-Werten: `0xF00D`, Version, Volk,
Geschlecht, Fraktion (166 Dominion, 167 Verbannte), Anzahl Merkmale, Anzahl Gesichtsregler,
dann Paare aus Merkmal und Wert. Die Gesichtsregler (Fließkommazahlen am Ende) sind aus
der Struktur abgeleitet, aber noch nicht an einem echten Code mit Reglern geprüft.

## 3D-Vorschau

`build_models.py` liest aus jedem Volksmodell (`Art/Character/<Volk>/<Geschlecht>/*.m3`) nur die Geometrie
(Positionen, UV, Indizes, Mesh-Gruppen) und schreibt sie nach `models/geo/`. Die Hauttexturen bleiben im
Client-Format (`models/tex/*.tex`) und werden im Browser von `web/src/lib/wstex.js` entpackt. Der Browser
setzt daraus pro Charakter einen Haut-Atlas zusammen (Regionen aus `ComponentRegionRect`, Masken aus
`skinMaskMap`) und zeigt Körper, Gesicht, Haare und Hörner mit three.js.

- **Färbung:** `itemColorSetId` → `ItemColorSet.dyeColorRampId00` → `DyeColorRamp.rampIndex` wählt eine Zeile aus
  `Art/Dev/DyeColor_Skin_Ramp.tex`; die `skinDyeMap` sagt, wie stark sie die Farbe ersetzt.
- **Skelett und Pose:** `pipeline/m3skel.py` liest Knochen, Animationsspuren und Sequenzen. Die Vorschau zeigt
  die Steh-Pose (Sequenz 150) per CPU-Skinning, umschaltbar auf die Grundpose (210).
- **Körperbau:** `ModelPose` Default_BodyType_A–F mit `modelPoseBlend`; die Werte stehen in den Körperbau-Spuren
  der Knochen (Zeiten 1000–2667, neutral 50000).
- **Gesichtsregler:** `CustomizationParameterMap`/`CustomizationParameter` (Knochen, Skalierung/Drehung/Position).
  Nur Vorschau: Stärken sind geschätzt, und das Format der Reglerwerte im Charakter-Code ist noch ungeprüft.

## 3D-Modelle auf den Detailseiten

`build_objects.py` liest Modelle und Texturen direkt aus `ClientData.archive` (kein Entpacken) und schreibt
`objects/index.json` (Art → Jabbithole-ID → Modell), `objects/m/*.json`, `objects/geo/*.bin`, `objects/tex/*.tex`.

- **Reittiere/Haustiere:** `game_preview_creature_id` → `Creature2` → `Creature2DisplayGroupEntry` →
  `Creature2DisplayInfo` (`assetPath`, `assetTexture00/01` für die Textur-Slots `modelTextureId00/01`,
  `modelMeshId..`). Hoverboards: `game_preview_hoverboard_item_id` ist eine `ItemDisplay`-ID.
- **Dekor:** `HousingDecorInfo.creature2IdActiveProp` (Kreatur) oder `HookAsset.asset`.
- **Items:** `Item2.itemDisplayId` → `ItemDisplay.objectModel` (`objectTexture0/1`); ohne eigenes Aussehen (die meisten
  Waffen) über `ItemDisplaySourceEntry` (itemSourceId, item2TypeId, Stufenbereich).
- **Reittier-Items:** `ItemSpecial.spell4IdOnActivate` → Effekt 125 (dataBits00 = Reittier-Zauber) → Effekt 36
  (dataBits00 Creature2, dataBits04 Hoverboard-ItemDisplay). Alle 340 aus dem Client stehen in `objects/mountitems.json`
  (Seite „Alle Reittiere (3D)“).
- Doppelseitige Modelle wiederholen jedes Dreieck mit umgekehrter Richtung; die Ansicht behält eins (sonst Normalen 0 = schwarz).
- Hoverboard-Farben stehen in Regionen-Texturen (`<name>.Hoverboard_<Region>.tex`, Layout 13); `m/*.json` listet die Teile,
  die Ansicht setzt den Atlas zusammen.
- **M3:** Indexgröße steht bei Geometrie +0x6c (2 oder 4, große Modelle haben u32-Indizes). Materialien sind
  0x30 Bytes mit Zahl/Offset von 0x128-Byte-Beschreibungen, die mit Farb- und Normal-Texturindex beginnen.
  Mesh-Varianten bilden Familien nach `ModelMesh.EnumName` (Mesh_Character01–…, Armor_Item01–…): ist eine
  Variante gelistet, wird sie gezeigt, sonst die Standardvariante (Bit 0x10000).
- Gezeigt wird die Grundpose ohne Animation.

## Rechtliches

Inoffizielles Fanprojekt. WildStar ist eine Marke von NCSOFT; keine Verbindung zu NCSOFT oder
Carbine Studios.
