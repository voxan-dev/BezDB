<script>
  // WildStar music and videos from YouTube. Nothing is loaded from YouTube until the visitor clicks
  // (or has allowed it once, localStorage bezdb.yt); embeds use youtube-nocookie.com.
  import { tx } from '../lib/i18n.js';

  const LISTS = [
    { key: 'music', list: 'PLYI9EPUJIJn-hHtogLyY4ecvW80Xx-_7M', start: 'ey0wgQYTwnU', shuffle: false,
      de: 'Musik', en: 'Music', fr: 'Musique',
      sde: 'Der Soundtrack von WildStar als Playlist.', sen: 'The WildStar soundtrack as a playlist.', sfr: 'La bande originale de WildStar en playlist.' },
    // the official channel's uploads (channel UChg9HfiT-DbivZnnMtjPUGw -> uploads list UU…), started at a random video
    { key: 'videos', list: 'UUhg9HfiT-DbivZnnMtjPUGw', shuffle: true, link: 'https://www.youtube.com/@WildStarOnline/videos',
      de: 'Videos', en: 'Videos', fr: 'Vidéos',
      sde: 'Trailer, Dev-Speaks und mehr vom offiziellen WildStar-Kanal, jedes Mal ab einem zufälligen Video.',
      sen: 'Trailers, dev speaks and more from the official WildStar channel, starting at a random video each time.',
      sfr: 'Bandes-annonces, dev speaks et plus de la chaîne officielle WildStar, à partir d’une vidéo au hasard.' },
  ];

  let allowed = $state(typeof localStorage !== 'undefined' && localStorage.getItem('bezdb.yt') === '1');
  let open = $state({});
  let remember = $state(false);

  function load(k) {
    open[k] = true;
    if (remember) { localStorage.setItem('bezdb.yt', '1'); allowed = true; }
  }
  function revoke() { localStorage.removeItem('bezdb.yt'); allowed = false; open = {}; }
  const src = (l) => {
    const q = new URLSearchParams({ list: l.list, rel: '0', modestbranding: '1' });
    if (l.shuffle) q.set('index', String(1 + Math.floor(Math.random() * 60)));
    return l.start && !l.shuffle ? `https://www.youtube-nocookie.com/embed/${l.start}?${q}` : `https://www.youtube-nocookie.com/embed/videoseries?${q}`;
  };
  const listUrl = (l) => l.link || `https://www.youtube.com/playlist?list=${l.list}`;
</script>

<div class="page">
  <h1>{tx('Musik & Videos', 'Music & videos', 'Musique et vidéos')}</h1>
  <p class="lead">{tx('Etwas Nexus für nebenbei.', 'A bit of Nexus on the side.', 'Un peu de Nexus en fond.')}</p>

  {#each LISTS as l (l.key)}
    <section>
      <h2 class="sec-h">{tx(l.de, l.en, l.fr)}</h2>
      <p class="muted">{tx(l.sde, l.sen, l.sfr)} <a href={listUrl(l)} target="_blank" rel="noopener">{tx('Auf YouTube öffnen', 'Open on YouTube', 'Ouvrir sur YouTube')} ↗</a></p>
      <div class="frame">
        {#if allowed || open[l.key]}
          <iframe src={src(l)} title={tx(l.de, l.en, l.fr)} loading="lazy" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>
        {:else}
          <div class="gate">
            <p>{tx('Beim Laden werden Daten an YouTube (Google) übertragen, zum Beispiel deine IP-Adresse.',
              'Loading sends data to YouTube (Google), such as your IP address.',
              'Le chargement transmet des données à YouTube (Google), par exemple votre adresse IP.')}</p>
            <button onclick={() => load(l.key)}>▶ {tx('Video laden', 'Load video', 'Charger la vidéo')}</button>
            <label><input type="checkbox" bind:checked={remember} /> {tx('Videos künftig immer laden', 'Always load videos from now on', 'Toujours charger les vidéos')}</label>
          </div>
        {/if}
      </div>
    </section>
  {/each}

  {#if allowed}
    <p class="muted small">{tx('Videos werden automatisch geladen.', 'Videos load automatically.', 'Les vidéos se chargent automatiquement.')} <button class="ghost" onclick={revoke}>{tx('Zustimmung widerrufen', 'Withdraw consent', 'Retirer le consentement')}</button></p>
  {/if}
</div>

<style>
  .lead { color: var(--text-2); margin-top: -.3rem; }
  section { margin: 1.6rem 0 2rem; max-width: 960px; }
  .frame { position: relative; aspect-ratio: 16 / 9; background: #000; border: 1px solid var(--line); }
  iframe { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; }
  .gate { position: absolute; inset: 0; display: grid; place-content: center; justify-items: center; gap: .8rem; padding: 1.2rem; text-align: center;
    background: repeating-linear-gradient(135deg, #141312 0 12px, #181716 12px 24px); }
  .gate p { max-width: 460px; color: var(--text-2); margin: 0; font-size: .9rem; }
  .gate button { background: var(--brand); color: #111; border: 0; padding: .6rem 1.2rem; font: inherit; font-weight: 700; border-radius: var(--r); cursor: pointer; }
  .gate label { font-size: .82rem; color: var(--muted); display: flex; gap: .4rem; align-items: center; }
  .small { font-size: .82rem; }
</style>
