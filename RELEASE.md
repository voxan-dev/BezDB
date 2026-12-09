# Datacube veröffentlichen (Cloudflare Pages + R2)

Aufbau:

| Teil | Wo | Adresse |
|---|---|---|
| App (HTML, JS, CSS, ~1 MB) | Cloudflare Pages, baut automatisch aus diesem Repo | `https://datacube.nexus` |
| Spieldaten (data, icons, objects, models, ui, maps, ~2 GB, ~20.000 Dateien) | Cloudflare R2, Bucket `datacube-data` | `https://data.datacube.nexus` |

Die Daten kommen nie ins Repo. Sie werden von deinem Rechner aus der lokalen Seite
(`bezdb-work\site`) mit rclone in den Bucket geladen. Pages allein reicht nicht, weil es
höchstens 20.000 Dateien pro Projekt erlaubt.

Kosten: Pages ist kostenlos. R2 ist bis 10 GB Speicher und 10 Mio. Abrufe im Monat kostenlos,
und der Datenverkehr nach außen kostet bei R2 nie etwas. Die Domain kostet etwa 11 $ im Jahr.

## 1. Konto und Domain

1. Konto anlegen auf <https://dash.cloudflare.com/sign-up>.
2. **Domain Registration → Register Domains**, `datacube.nexus` suchen und kaufen.
   Die Domain liegt danach direkt als Zone im Konto.

## 2. R2-Bucket für die Daten

1. **R2 Object Storage**: R2 aktivieren. Dafür braucht Cloudflare eine Zahlungsart, abgebucht wird
   erst über dem Gratis-Kontingent.
2. **Create bucket**, Name `datacube-data`, Standort Automatic.
3. Im Bucket **Settings → Custom Domains → Connect Domain**: `data.datacube.nexus`.
4. Im Bucket **Settings → CORS Policy → Edit**: den Inhalt von `deploy/r2-cors.json` einfügen.
   So darf die App unter datacube.nexus Schriften und Modelle von data.datacube.nexus laden.
5. **R2 → Manage R2 API Tokens → Create API token**: Berechtigung *Object Read & Write*, nur für den
   Bucket `datacube-data`. Notiere dir Access Key ID, Secret Access Key und den Endpoint
   (`https://<ACCOUNT_ID>.r2.cloudflarestorage.com`).

## 3. Daten hochladen (rclone, Windows)

1. `rclone.exe` von <https://rclone.org/downloads/> (Windows, 64 Bit) neben `deploy\upload-data.bat` legen.
2. Einmalig den Zugang einrichten (Werte aus Schritt 2.5 einsetzen):

   ```bat
   rclone config create r2 s3 provider=Cloudflare access_key_id=DEIN_KEY secret_access_key=DEIN_SECRET endpoint=https://ACCOUNT_ID.r2.cloudflarestorage.com acl=private
   ```

3. `deploy\upload-data.bat` doppelklicken. Der erste Lauf überträgt rund 2 GB. Danach gehen nur
   noch geänderte Dateien hoch, zum Beispiel nach einem neuen Pipeline-Lauf.
4. Test im Browser: `https://data.datacube.nexus/objects/index.json` muss JSON anzeigen.

## 4. App auf Pages

1. **Workers & Pages → Create → Pages → Connect to Git**, GitHub verbinden und `voxan-dev/BezDB` wählen.
2. Einstellungen:
   - Production branch: `claude/project-thread-duxydx` (oder `main`, sobald es den gibt)
   - Framework preset: None
   - Root directory: `web`
   - Build command: `npm ci && npm run build`
   - Build output directory: `dist`
3. **Environment variables** (Production), siehe auch `web/.env.example`:
   - `NODE_VERSION` = `22`
   - `VITE_DATA_URL` = `https://data.datacube.nexus`
   - optional (ohne sie zeigt die Seite nur "Rechtliche Hinweise" statt Impressum):
   - `VITE_IMPRINT_NAME` = dein Name
   - `VITE_IMPRINT_ADDRESS` = Anschrift, Zeilen mit `|` getrennt, z. B. `Musterstr. 1|12345 Musterstadt|Deutschland`
   - `VITE_IMPRINT_EMAIL` = Kontaktadresse

   Die Impressum-Angaben stehen so nur in Cloudflare und nicht im Repo.
4. **Save and Deploy**. Danach unter **Custom domains → Set up a custom domain**: `datacube.nexus`.
   Optional zusätzlich `www.datacube.nexus`.

Jeder Push auf den Production branch baut die App neu. Daten aktualisierst du getrennt mit
`deploy\upload-data.bat`.

## 5. Vor dem Freischalten prüfen

- Impressum und Datenschutz (Links unten auf jeder Seite) zeigen deine Angaben.
- Ein Reittier im 3D-Viewer, eine Karte (Gebiete) und der Charakter-Customizer laden.
- Die Seite „Musik & Videos“ lädt YouTube erst nach dem Klick.

## Rechtliches (kurz)

- Impressumspflicht nach § 5 DDG: Name und ladungsfähige Anschrift. Ohne eigene Adresse geht
  eine Impressum-Adresse von einem Dienstleister.
- Die Datenschutzerklärung (`web/src/components/Legal.svelte`) beschreibt Cloudflare,
  den lokalen Speicher im Browser und die YouTube-Einbettung erst nach Zustimmung. Wenn neue
  Dienste dazukommen (Analyse, Schriften von außen, Kommentare), muss sie ergänzt werden.
- Spielinhalte gehören NCSOFT. Die Seite ist ein nicht kommerzielles Fanprojekt ohne Werbung und
  ohne Spenden, mit Fan-Hinweis im Fuß und im Impressum.

## Bezgelor-Neuigkeiten auf der Startseite

Die Leiste mit Vorschaukarten oben auf der Startseite (Klick öffnet ein Popup) zeigt die News von bezgelor.com/news und die Release Notes
von bezgelor.com/community/release-notes. Beides holt die Pages Function `web/functions/api/news.js`
(Adresse `/api/news`) aus dem öffentlichen Repo jrimmer/bezgelor auf GitHub
(`news.ex` und `release_notes.json`) und hält das Ergebnis 30 Minuten im Cloudflare-Cache; fällt
GitHub aus, liefert sie bis zu eine Woche die letzte gute Fassung. Cloudflare Pages baut den Ordner
`web/functions` beim normalen Git-Deploy automatisch mit, es braucht keine Einstellung und keinen
Schlüssel. `npm run dev` und `npm run preview` beantworten `/api/news` genauso. Die lokale
statische Kopie (BezDB-starten.bat) hat keine Function: dort bleibt die Galerie einfach weg.
