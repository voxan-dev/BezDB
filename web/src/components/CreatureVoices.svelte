<script>
  // Creature page: who speaks this character, from the game's own credits (English, German and French cast).
  // Data: pipeline/build_credits.py -> data/credits/voices.json {creature page id: [[lang, actor, role], ...]}.
  import { D } from '../lib/base.js';
  import { app } from '../lib/state.svelte.js';
  import { tx } from '../lib/i18n.js';

  let { id } = $props();

  let voices = null;
  let rows = $state([]);
  const LANG = { en: ['Englisch', 'English', 'Anglais'], de: ['Deutsch', 'German', 'Allemand'], fr: ['Französisch', 'French', 'Français'] };
  // the page language's cast first, then the others in a fixed order
  const order = $derived([app.lang, ...['en', 'de', 'fr'].filter((l) => l !== app.lang)]);

  $effect(() => {
    voices ||= fetch(D + 'data/credits/voices.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
    voices.then((v) => { rows = v[id] || []; });
  });
  const sorted = $derived([...rows].sort((a, b) => order.indexOf(a[0]) - order.indexOf(b[0])));
  const href = (lang, actor) => `#/credits?v=${lang}&q=${encodeURIComponent(actor)}`;
</script>

{#if sorted.length}
  <section class="card">
    <h2>{tx('Sprecher', 'Voice actors', 'Doublage')}</h2>
    <table>
      <tbody>
        {#each sorted as [lang, actor, role]}
          <tr>
            <td class="l muted">{tx(...LANG[lang])}</td>
            <td><a href={href(lang, actor)}>{actor}</a></td>
            <td class="role muted">{tx('als', 'as', 'dans le rôle de')} {role}</td>
          </tr>
        {/each}
      </tbody>
    </table>
    <p class="note">{tx('Aus den Mitwirkenden des Spielclients; jede Sprachfassung hat ihre eigene Besetzung.',
      'From the game client’s credits; each language version has its own cast.',
      'D’après le générique du client du jeu ; chaque version linguistique a sa propre distribution.')}
      <a href="#/credits">{tx('Alle Mitwirkenden', 'All credits', 'Tout le générique')}</a></p>
  </section>
{/if}

<style>
  table { width: 100%; border-collapse: collapse; }
  td { padding: .3rem .4rem; font-size: .9rem; border-bottom: 1px solid var(--line-soft); }
  tr:last-child td { border-bottom: 0; }
  .l { width: 8rem; white-space: nowrap; }
  .role { text-align: right; }
  h2 { font-size: 1.2rem; color: var(--text); margin: 0 0 .45rem; padding-bottom: .3rem; border-bottom: 1px solid var(--line); }
  .note { margin: .7rem 0 0; font-size: .8rem; color: var(--muted); line-height: 1.5; }
</style>
