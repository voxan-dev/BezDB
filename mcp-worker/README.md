# Datacube-Connector (MCP-Server)

Ein kleiner Server auf Cloudflare Workers, über den Claude den Datacube durchsuchen kann.
Einmal in claude.ai als Custom Connector eingetragen, steht er in jedem Chat und jedem Projekt
zur Verfügung ("Was droppt der Furchtbringer?", "Zeig mir alle lila Brustteile schwerer Rüstung
ab Stufe 50", "Wo bekomme ich das Kriegsschwein?").

| Teil | Wo |
|---|---|
| Server-Code (dieser Ordner, eine Datei `src/index.js`) | Cloudflare Worker `datacube-mcp` unter `https://mcp.datacube.nexus/mcp` |
| Daten | derselbe R2-Bucket `datacube-data` wie die Seite, Ordner `mcp/` |
| Daten-Index bauen | `pipeline/build_mcp.py` (aus `site\data` → `site\mcp`) |

Kosten: keine. Der Workers-Gratisplan erlaubt 100.000 Aufrufe am Tag, die Lesezugriffe auf R2
liegen weit unter dem Gratis-Kontingent.

## Werkzeuge, die Claude bekommt

| Werkzeug | Was es tut |
|---|---|
| `search` | Einträge aller Arten nach Namen suchen (Englisch, Deutsch, Französisch) |
| `get` | Ein Eintrag mit allen Daten: Werte, Beute, Händler, Quests, Belohnungen, Fundzonen … |
| `browse` | Listen filtern wie die Tabellen der Seite (Kategorie/Zone, Stufe, Qualität, Slot, Fraktion) |
| `mounts` | Alle ~340 Reittier-Gegenstände, nach Namen gefiltert |

Jede Antwort enthält den Link zur Datacube-Seite des Eintrags.

## Wie der Code funktioniert (kurz, für C/Python-Leute)

* Ein Worker ist eine JavaScript-Funktion `fetch(request, env)`, die Cloudflare bei jedem
  HTTP-Aufruf startet, ähnlich einem CGI-Programm oder einem Flask-Handler. `env.DATA` ist der
  R2-Bucket (in `wrangler.toml` als "Binding" eingetragen).
* MCP ist JSON-RPC: Claude schickt per POST `{"method": "tools/call", "params": {...}}`, der
  Worker antwortet mit JSON. Am Ende von `src/index.js` steht dieser Teil (`rpc()`), darüber die
  vier Werkzeuge als normale `async`-Funktionen. `await` heißt nur "warte auf das Ergebnis"
  (hier: Datei aus R2 lesen).
* Warum ein eigener Index? Im Gratisplan darf ein Aufruf nur etwa 10 ms Rechenzeit verbrauchen.
  `search.json` (16 MB) zu parsen dauert viel länger. Darum zerlegt `build_mcp.py` die Daten
  vorab in kleine Stücke: Die Suche lädt nur die Datei für die ersten 3–4 Buchstaben des
  längsten Suchworts (`mcp/s/kri.json` für "Kriegsschwein"), `get` nur die Datei mit 40 Einträgen,
  in der die ID steht (`mcp/d/items/<id % Anzahl>.json`). Einmal gelesene Dateien bleiben im
  Speicher, solange Cloudflare die Worker-Instanz behält, höchstens aber 10 Minuten. Neue Daten
  sind also spätestens 10 Minuten nach dem Hochladen sichtbar.
* Kein Login: Die Daten sind ohnehin öffentlich, und der Worker kann nur lesen.

## Einrichten (einmalig)

Voraussetzungen: Node.js 22 oder neuer (unter Windows oder in WSL2), das Cloudflare-Konto mit dem
Bucket `datacube-data` und der Domain `datacube.nexus`.

1. Daten-Index hochladen. `site\mcp` ist schon gebaut, `deploy\upload-data.bat` lädt den
   Ordner jetzt mit hoch (beim ersten Mal ~8.000 Dateien, ~380 MB). Einfach ausführen:

   ```bat
   deploy\upload-data.bat
   ```

2. In diesem Ordner Wrangler (das Cloudflare-Werkzeug) installieren und anmelden:

   ```bat
   cd D:\...\bezdb\mcp-worker
   npm install
   npx wrangler login
   ```

   Der Login öffnet den Browser, dort "Allow" klicken. In WSL2 öffnet sich evtl. kein Browser:
   dann den angezeigten Link selbst unter Windows öffnen.

3. Hochladen:

   ```bat
   npx wrangler deploy
   ```

   Wrangler legt den Worker `datacube-mcp` an, verbindet ihn mit dem Bucket und richtet
   `mcp.datacube.nexus` samt Zertifikat ein. Das Zertifikat braucht beim ersten Mal ein paar
   Minuten.

4. Prüfen: <https://mcp.datacube.nexus> im Browser öffnen. Es muss
   `Datacube MCP server. Connector URL: https://mcp.datacube.nexus/mcp` erscheinen.

5. In claude.ai eintragen: **Settings → Connectors → Add custom connector**,
   Name `Datacube`, URL `https://mcp.datacube.nexus/mcp`, **Add**. Danach in einem Chat
   über das Werkzeug-Menü (Regler-Symbol unten im Eingabefeld) prüfen, dass "Datacube"
   eingeschaltet ist. In Claude Code geht es auch:
   `claude mcp add --transport http datacube https://mcp.datacube.nexus/mcp`.

## Nach einem Daten-Neubau

Wenn `build_all.py` neue Daten in `site\data` geschrieben hat, den Index neu bauen und hochladen:

```bat
py pipeline\build_mcp.py --site "D:\__03__Dev\jabbithole-data-reloaded-users-free\bezdb-work\site"
deploy\upload-data.bat
```

(In WSL2: `python3 pipeline/build_mcp.py --site /mnt/d/__03__Dev/jabbithole-data-reloaded-users-free/bezdb-work/site`.)
Der Bau dauert 2–4 Minuten. Der Worker selbst muss dafür nicht neu hochgeladen werden, nur wenn
sich `src/index.js` ändert (`npx wrangler deploy`).

## Lokal ausprobieren

```bat
npx wrangler dev --remote
```

startet den Worker unter <http://localhost:8787> mit dem echten Bucket. Ohne `--remote` nimmt
Wrangler einen leeren lokalen Bucket.

## Fehlersuche

* Logs live ansehen: `npx wrangler tail`
* "Exceeded CPU Limit" in den Logs: Eine Datei ist zu groß für die 10 ms des Gratisplans.
  Abhilfe: in `build_mcp.py` `SHARD_MAX`/`LIST_MAX` kleiner stellen, oder den Workers-Paid-Plan
  (5 $/Monat, 30 s Rechenzeit) nehmen.
