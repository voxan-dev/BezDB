<script>
  // Legal notes / Impressum (§ 5 DDG) and privacy policy in German, English and French.
  // Operator details are optional build-time env vars (VITE_IMPRINT_NAME, VITE_IMPRINT_ADDRESS with "|" as
  // line break, VITE_IMPRINT_EMAIL); without them only the fan notice is shown.
  import { app } from '../lib/state.svelte.js';
  let { page } = $props();
  const env = import.meta.env;
  const name = env.VITE_IMPRINT_NAME || '';
  const address = (env.VITE_IMPRINT_ADDRESS || '').split('|').map((s) => s.trim()).filter(Boolean);
  const email = env.VITE_IMPRINT_EMAIL || '';
  const contact = !!(name || email);
  const L = $derived(app.lang === 'en' || app.lang === 'fr' ? app.lang : 'de');

  const T = {
    de: {
      legal: 'Rechtliche Hinweise', imprint: 'Impressum', ddg: 'Angaben gemäß § 5 DDG', contactH: 'Kontakt',
      mstv: 'Verantwortlich für den Inhalt nach § 18 Abs. 2 MStV', sameAddr: 'Anschrift wie oben.',
      projectH: 'Hinweis zum Projekt',
      project: 'Datacube ist ein privates, nicht kommerzielles Fanprojekt ohne Werbung und ohne Spenden. WildStar ist eine Marke von NCSOFT. Datacube steht in keiner Verbindung zu NCSOFT oder Carbine Studios. Spielnamen, Texte, Symbole, Modelle und Texturen stammen aus dem Spielclient und sind Eigentum ihrer jeweiligen Rechteinhaber.',
      takedownC: 'Rechteinhaber, die eine Entfernung wünschen, erreichen mich über die oben genannte Adresse; berechtigte Hinweise setze ich umgehend um.',
      takedown: 'Berechtigte Hinweise von Rechteinhabern setze ich umgehend um.',
      linksH: 'Haftung für Links',
      links: 'Für die Inhalte verlinkter externer Seiten sind ausschließlich deren Betreiber verantwortlich. Bei Bekanntwerden von Rechtsverletzungen entferne ich entsprechende Links umgehend.',
      privacy: 'Datenschutzerklärung', binding: '', ctrl: 'Verantwortlicher',
      shortH: 'Kurz gesagt',
      short: 'Datacube setzt keine Cookies, verwendet keine Analyse- oder Tracking-Dienste und keine Werbung. Schriften und Daten werden von dieser Seite selbst ausgeliefert.',
      hostH: 'Hosting und Server-Protokolle',
      host: 'Die Seite und ihre Daten werden über Cloudflare ausgeliefert (Cloudflare, Inc., 101 Townsend St., San Francisco, CA 94107, USA; Pages und R2). Beim Aufruf verarbeitet Cloudflare technisch notwendige Daten wie IP-Adresse, Zeitpunkt, abgerufene Datei, Browser-Kennung und Referrer, um die Seite auszuliefern und vor Angriffen zu schützen. Rechtsgrundlage ist Art. 6 Abs. 1 lit. f DSGVO (berechtigtes Interesse an einer sicheren und schnellen Auslieferung). Cloudflare ist unter dem EU-US Data Privacy Framework zertifiziert; zusätzlich gelten die Standardvertragsklauseln der EU-Kommission. Ich selbst werte diese Daten nicht aus. Die Bezgelor-Neuigkeiten auf der Startseite holt der Cloudflare-Server selbst von GitHub (öffentliche Quelldatei von bezgelor.com); dein Browser verbindet sich dafür weder mit GitHub noch mit bezgelor.com.',
      details: 'Details',
      storeH: 'Lokaler Speicher im Browser',
      store: 'Einstellungen und Komfortfunktionen werden nur in deinem Browser gespeichert (localStorage) und nie an mich übertragen: Sprache und Untertitel-Sprache, „Zuletzt angesehen“, Merkliste, Charakter-Customizer-Stand und deine Zustimmung zu YouTube-Videos. Du kannst sie jederzeit über die Browser-Einstellungen löschen. Rechtsgrundlage ist § 25 Abs. 2 Nr. 2 TDDDG (vom Nutzer gewünschte Funktion).',
      ytH: 'YouTube-Videos',
      yt: 'Auf der Seite „Musik & Videos“ können Videos von YouTube (Google Ireland Limited, Gordon House, Barrow Street, Dublin 4, Irland) eingebettet werden. Sie werden erst geladen, wenn du ausdrücklich zustimmst, und dann über youtube-nocookie.com. Ab diesem Moment überträgt dein Browser Daten wie die IP-Adresse an Google; Google kann dabei Daten auch in die USA übermitteln. Rechtsgrundlage ist deine Einwilligung (Art. 6 Abs. 1 lit. a DSGVO, § 25 Abs. 1 TDDDG), die du auf derselben Seite jederzeit widerrufen kannst.',
      rightsH: 'Deine Rechte',
      rights: 'Du hast das Recht auf Auskunft, Berichtigung, Löschung, Einschränkung der Verarbeitung, Datenübertragbarkeit und Widerspruch (Art. 15–21 DSGVO) sowie das Recht, dich bei einer Datenschutz-Aufsichtsbehörde zu beschweren (Art. 77 DSGVO). Da ich selbst keine personenbezogenen Daten speichere, wende dich zu den Server-Protokollen bitte auch an Cloudflare.',
      asOf: 'Stand: Dezember 2026',
    },
    en: {
      legal: 'Legal notes', imprint: 'Legal notice (Impressum)', ddg: 'Information pursuant to § 5 DDG (German Digital Services Act)', contactH: 'Contact',
      mstv: 'Responsible for content pursuant to § 18 (2) MStV', sameAddr: 'address as above.',
      projectH: 'About this project',
      project: 'Datacube is a private, non-commercial fan project without ads or donations. WildStar is a trademark of NCSOFT. Datacube is not affiliated with NCSOFT or Carbine Studios. Game names, texts, icons, models and textures come from the game client and are the property of their respective owners.',
      takedownC: 'Rights holders who want something removed can reach me at the address above; justified requests are handled promptly.',
      takedown: 'Justified requests from rights holders are handled promptly.',
      linksH: 'Liability for links',
      links: 'The operators of linked external sites are solely responsible for their content. If I become aware of any infringement, I will remove the link promptly.',
      privacy: 'Privacy policy', binding: 'The German version of this page is legally binding.', ctrl: 'Controller',
      shortH: 'In short',
      short: 'Datacube sets no cookies and uses no analytics, tracking or advertising. Fonts and data are served by this site itself.',
      hostH: 'Hosting and server logs',
      host: 'The site and its data are delivered via Cloudflare (Cloudflare, Inc., 101 Townsend St., San Francisco, CA 94107, USA; Pages and R2). When you visit, Cloudflare processes technically necessary data such as IP address, time, requested file, browser identifier and referrer in order to deliver the site and protect it from attacks. The legal basis is Art. 6(1)(f) GDPR (legitimate interest in secure and fast delivery). Cloudflare is certified under the EU-US Data Privacy Framework; the European Commission’s standard contractual clauses also apply. I do not analyse this data myself. The Bezgelor news on the start page is fetched by the Cloudflare server itself from GitHub (the public source file of bezgelor.com); your browser does not connect to GitHub or bezgelor.com for it.',
      details: 'Details',
      storeH: 'Local storage in your browser',
      store: 'Settings and convenience features are stored only in your browser (localStorage) and never sent to me: language and subtitle language, “recently viewed”, saved items, character customizer state and your consent to YouTube videos. You can delete them at any time in your browser settings. The legal basis is § 25(2) no. 2 TDDDG (function requested by the user).',
      ytH: 'YouTube videos',
      yt: 'The “Music & Videos” page can embed videos from YouTube (Google Ireland Limited, Gordon House, Barrow Street, Dublin 4, Ireland). They load only after you explicitly agree, and then via youtube-nocookie.com. From that moment your browser sends data such as your IP address to Google; Google may also transfer data to the USA. The legal basis is your consent (Art. 6(1)(a) GDPR, § 25(1) TDDDG), which you can withdraw at any time on the same page.',
      rightsH: 'Your rights',
      rights: 'You have the right of access, rectification, erasure, restriction of processing, data portability and objection (Art. 15–21 GDPR) and the right to lodge a complaint with a data protection supervisory authority (Art. 77 GDPR). As I do not store any personal data myself, please also contact Cloudflare regarding server logs.',
      asOf: 'As of December 2026',
    },
    fr: {
      legal: 'Mentions légales', imprint: 'Mentions légales (Impressum)', ddg: 'Informations selon le § 5 DDG (loi allemande sur les services numériques)', contactH: 'Contact',
      mstv: 'Responsable du contenu selon le § 18, al. 2 MStV', sameAddr: 'adresse ci-dessus.',
      projectH: 'À propos du projet',
      project: 'Datacube est un projet de fans privé et non commercial, sans publicité ni dons. WildStar est une marque de NCSOFT. Datacube n’est pas affilié à NCSOFT ni à Carbine Studios. Les noms, textes, icônes, modèles et textures du jeu proviennent du client du jeu et appartiennent à leurs ayants droit respectifs.',
      takedownC: 'Les ayants droit qui souhaitent un retrait peuvent me joindre à l’adresse ci-dessus ; les demandes justifiées sont traitées sans délai.',
      takedown: 'Les demandes justifiées des ayants droit sont traitées sans délai.',
      linksH: 'Responsabilité pour les liens',
      links: 'Les exploitants des sites externes liés sont seuls responsables de leur contenu. Si j’ai connaissance d’une infraction, je supprime le lien sans délai.',
      privacy: 'Politique de confidentialité', binding: 'La version allemande de cette page fait foi.', ctrl: 'Responsable du traitement',
      shortH: 'En bref',
      short: 'Datacube ne dépose aucun cookie et n’utilise ni outil d’analyse, ni suivi, ni publicité. Les polices et les données sont servies par ce site lui-même.',
      hostH: 'Hébergement et journaux du serveur',
      host: 'Le site et ses données sont diffusés via Cloudflare (Cloudflare, Inc., 101 Townsend St., San Francisco, CA 94107, États-Unis ; Pages et R2). Lors de votre visite, Cloudflare traite des données techniquement nécessaires telles que l’adresse IP, l’heure, le fichier demandé, l’identifiant du navigateur et le référent, afin de diffuser le site et de le protéger contre les attaques. La base juridique est l’art. 6, par. 1, point f) du RGPD (intérêt légitime à une diffusion sûre et rapide). Cloudflare est certifié au titre du EU-US Data Privacy Framework ; les clauses contractuelles types de la Commission européenne s’appliquent également. Je n’analyse pas moi-même ces données. Les actualités de Bezgelor sur la page d’accueil sont récupérées par le serveur Cloudflare lui-même sur GitHub (fichier source public de bezgelor.com) ; votre navigateur ne se connecte pour cela ni à GitHub ni à bezgelor.com.',
      details: 'Détails',
      storeH: 'Stockage local dans le navigateur',
      store: 'Les réglages et fonctions de confort sont enregistrés uniquement dans votre navigateur (localStorage) et ne me sont jamais transmis : langue et langue des sous-titres, « consultés récemment », liste de favoris, état du créateur de personnage et votre accord pour les vidéos YouTube. Vous pouvez les supprimer à tout moment dans les réglages du navigateur. La base juridique est le § 25, al. 2, n° 2 TDDDG (fonction demandée par l’utilisateur).',
      ytH: 'Vidéos YouTube',
      yt: 'La page « Musique & vidéos » peut intégrer des vidéos de YouTube (Google Ireland Limited, Gordon House, Barrow Street, Dublin 4, Irlande). Elles ne se chargent qu’après votre accord explicite, puis via youtube-nocookie.com. À partir de ce moment, votre navigateur transmet des données comme l’adresse IP à Google ; Google peut aussi transférer des données vers les États-Unis. La base juridique est votre consentement (art. 6, par. 1, point a) du RGPD, § 25, al. 1 TDDDG), que vous pouvez retirer à tout moment sur la même page.',
      rightsH: 'Vos droits',
      rights: 'Vous disposez d’un droit d’accès, de rectification, d’effacement, de limitation du traitement, de portabilité et d’opposition (art. 15 à 21 du RGPD) ainsi que du droit d’introduire une réclamation auprès d’une autorité de protection des données (art. 77 du RGPD). Comme je ne conserve moi-même aucune donnée personnelle, adressez-vous aussi à Cloudflare pour les journaux du serveur.',
      asOf: 'État : décembre 2026',
    },
  };
  const t = $derived(T[L]);
</script>

<article class="page legal">
  {#if page === 'impressum'}
    {#if name}
      <h1>{t.imprint}</h1>
      <h2>{t.ddg}</h2>
      <p>{name}<br />{#each address as l}{l}<br />{/each}</p>
      {#if email}<h2>{t.contactH}</h2><p>E-Mail: <a href="mailto:{email}">{email}</a></p>{/if}
      <h2>{t.mstv}</h2>
      <p>{name}, {t.sameAddr}</p>
    {:else}
      <h1>{t.legal}</h1>
    {/if}
    <h2>{t.projectH}</h2>
    <p>{t.project} {contact ? t.takedownC : t.takedown}</p>
    <h2>{t.linksH}</h2>
    <p>{t.links}</p>
  {:else}
    <h1>{t.privacy}</h1>
    {#if t.binding}<p class="muted">{t.binding}</p>{/if}
    {#if contact}
      <h2>{t.ctrl}</h2>
      <p>{name}{#each address as l}, {l}{/each}{#if email}{name ? ', ' : ''}<a href="mailto:{email}">{email}</a>{/if}</p>
    {/if}
    <h2>{t.shortH}</h2>
    <p>{t.short}</p>
    <h2>{t.hostH}</h2>
    <p>{t.host} {t.details}: <a href="https://www.cloudflare.com/privacypolicy/" rel="noopener" target="_blank">cloudflare.com/privacypolicy</a>.</p>
    <h2>{t.storeH}</h2>
    <p>{t.store}</p>
    <h2>{t.ytH}</h2>
    <p>{t.yt} {t.details}: <a href="https://policies.google.com/privacy" rel="noopener" target="_blank">policies.google.com/privacy</a>.</p>
    <h2>{t.rightsH}</h2>
    <p>{t.rights}</p>
    <p class="muted">{t.asOf}</p>
  {/if}
</article>

<style>
  .legal { max-width: 760px; }
  .legal h2 { font-size: 1.1rem; margin: 1.4rem 0 .4rem; }
  .legal p { line-height: 1.55; }
</style>
