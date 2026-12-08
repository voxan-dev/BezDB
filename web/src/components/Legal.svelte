<script>
  // Impressum (§ 5 DDG) and privacy policy. The operator's details come from build-time env vars
  // (VITE_IMPRINT_NAME, VITE_IMPRINT_ADDRESS with "|" as line break, VITE_IMPRINT_EMAIL) so they stay
  // out of the repository: put them in web/.env.production.local.
  import { tx } from '../lib/i18n.js';
  import { app } from '../lib/state.svelte.js';
  let { page } = $props();
  const env = import.meta.env;
  const name = env.VITE_IMPRINT_NAME || '';
  const address = (env.VITE_IMPRINT_ADDRESS || '').split('|').map((s) => s.trim()).filter(Boolean);
  const email = env.VITE_IMPRINT_EMAIL || '';
  const de = $derived(app.lang === 'de');
</script>

<article class="page legal">
  {#if page === 'impressum'}
    <h1>Impressum</h1>
    {#if !de}<p class="muted">{tx('', 'Legal notice required by German law (§ 5 DDG).', 'Mentions légales requises par la loi allemande (§ 5 DDG).')}</p>{/if}
    <h2>Angaben gemäß § 5 DDG</h2>
    {#if name}
      <p>{name}<br />{#each address as l}{l}<br />{/each}</p>
    {:else}
      <p class="warn">Angaben fehlen (VITE_IMPRINT_NAME / VITE_IMPRINT_ADDRESS).</p>
    {/if}
    <h2>Kontakt</h2>
    <p>{#if email}E-Mail: <a href="mailto:{email}">{email}</a>{:else}<span class="warn">E-Mail fehlt (VITE_IMPRINT_EMAIL).</span>{/if}</p>
    <h2>Verantwortlich für den Inhalt nach § 18 Abs. 2 MStV</h2>
    <p>{name || '–'}, Anschrift wie oben.</p>
    <h2>Hinweis zum Projekt</h2>
    <p>Datacube ist ein privates, nicht kommerzielles Fanprojekt ohne Werbung und ohne Spenden. WildStar ist eine Marke von NCSOFT.
      Datacube steht in keiner Verbindung zu NCSOFT oder Carbine Studios. Spielnamen, Texte, Symbole, Modelle und Texturen
      stammen aus dem Spielclient und sind Eigentum ihrer jeweiligen Rechteinhaber. Rechteinhaber, die eine Entfernung wünschen,
      erreichen mich über die oben genannte Adresse; berechtigte Hinweise setze ich umgehend um.</p>
    <h2>Haftung für Links</h2>
    <p>Für die Inhalte verlinkter externer Seiten sind ausschließlich deren Betreiber verantwortlich. Bei Bekanntwerden von
      Rechtsverletzungen entferne ich entsprechende Links umgehend.</p>
  {:else}
    <h1>Datenschutzerklärung</h1>
    {#if !de}<p class="muted">{tx('', 'Privacy policy (German version is binding). In short: no cookies, no tracking; YouTube only loads after you click.', 'Politique de confidentialité (la version allemande fait foi). En bref : pas de cookies, pas de suivi ; YouTube ne se charge qu’après un clic.')}</p>{/if}
    <h2>1. Verantwortlicher</h2>
    <p>{name || '–'}{#each address as l}, {l}{/each}{#if email}, <a href="mailto:{email}">{email}</a>{/if}</p>
    <h2>2. Kurz gesagt</h2>
    <p>Datacube setzt keine Cookies, verwendet keine Analyse- oder Tracking-Dienste und keine Werbung. Schriften und Daten werden
      von dieser Seite selbst ausgeliefert.</p>
    <h2>3. Hosting und Server-Protokolle</h2>
    <p>Die Seite und ihre Daten werden über Cloudflare ausgeliefert (Cloudflare, Inc., 101 Townsend St., San Francisco, CA 94107, USA;
      Pages und R2). Beim Aufruf verarbeitet Cloudflare technisch notwendige Daten wie IP-Adresse, Zeitpunkt, abgerufene Datei,
      Browser-Kennung und Referrer, um die Seite auszuliefern und vor Angriffen zu schützen. Rechtsgrundlage ist Art. 6 Abs. 1
      lit. f DSGVO (berechtigtes Interesse an einer sicheren und schnellen Auslieferung). Cloudflare ist unter dem EU-US Data Privacy
      Framework zertifiziert; zusätzlich gelten die Standardvertragsklauseln der EU-Kommission. Ich selbst werte diese Daten nicht aus.
      Details: <a href="https://www.cloudflare.com/privacypolicy/" rel="noopener" target="_blank">cloudflare.com/privacypolicy</a>.</p>
    <h2>4. Lokaler Speicher im Browser</h2>
    <p>Einstellungen und Komfortfunktionen werden nur in deinem Browser gespeichert (localStorage) und nie an mich übertragen:
      Sprache und Untertitel-Sprache, „Zuletzt angesehen“, Merkliste, Charakter-Customizer-Stand und deine Zustimmung zu
      YouTube-Videos. Du kannst sie jederzeit über die Browser-Einstellungen löschen. Rechtsgrundlage ist § 25 Abs. 2 Nr. 2 TDDDG
      (vom Nutzer gewünschte Funktion).</p>
    <h2>5. YouTube-Videos</h2>
    <p>Auf der Seite „Musik &amp; Videos“ können Videos von YouTube (Google Ireland Limited, Gordon House, Barrow Street, Dublin 4, Irland)
      eingebettet werden. Sie werden erst geladen, wenn du ausdrücklich zustimmst, und dann über youtube-nocookie.com. Ab diesem
      Moment überträgt dein Browser Daten wie die IP-Adresse an Google; Google kann dabei Daten auch in die USA übermitteln.
      Rechtsgrundlage ist deine Einwilligung (Art. 6 Abs. 1 lit. a DSGVO, § 25 Abs. 1 TDDDG), die du auf derselben Seite jederzeit
      widerrufen kannst. Details: <a href="https://policies.google.com/privacy" rel="noopener" target="_blank">policies.google.com/privacy</a>.</p>
    <h2>6. Deine Rechte</h2>
    <p>Du hast das Recht auf Auskunft, Berichtigung, Löschung, Einschränkung der Verarbeitung, Datenübertragbarkeit und Widerspruch
      (Art. 15–21 DSGVO) sowie das Recht, dich bei einer Datenschutz-Aufsichtsbehörde zu beschweren (Art. 77 DSGVO).
      Da ich selbst keine personenbezogenen Daten speichere, wende dich zu den Server-Protokollen bitte auch an Cloudflare.</p>
    <p class="muted">Stand: Dezember 2026</p>
  {/if}
</article>

<style>
  .legal { max-width: 760px; }
  .legal h2 { font-size: 1.1rem; margin: 1.4rem 0 .4rem; }
  .legal p { line-height: 1.55; }
  .warn { color: #e0a040; }
</style>
