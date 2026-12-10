<script>
  // Rune sets (#/sets): WildStar's item sets are rune sets. Each rune of a set adds its set power when it sits in
  // a rune slot of worn gear; a bonus is active once the set's power reaches it (ItemSet / ItemSetBonus).
  import { app, nm } from '../lib/state.svelte.js';
  import { tx } from '../lib/i18n.js';
  import Icon from './Icon.svelte';
  import { gearMeta, runeItems } from '../lib/gear.js';

  let meta = $state(null);
  let runes = $state([]);
  let err = $state(null);
  let q = $state('');
  Promise.all([gearMeta(), runeItems()]).then(([m, r]) => { meta = m; runes = r; }).catch((e) => (err = e.message));

  const sel = $derived(Number(app.route.query.get('id')) || null);
  const members = $derived.by(() => {
    const out = {};
    for (const r of runes) if (r.s) (out[r.s] ||= []).push(r);
    return out;
  });
  const sets = $derived.by(() => {
    if (!meta) return [];
    const w = q.trim().toLowerCase();
    return Object.entries(meta.sets).map(([id, s]) => ({ id: Number(id), ...s, runes: members[id] || [] }))
      .filter((s) => !w || `${s.n} ${s.nd || ''} ${s.nf || ''}`.toLowerCase().includes(w))
      .sort((a, z) => (a.id === sel ? -1 : z.id === sel ? 1 : nm(a).localeCompare(nm(z), app.lang)));
  });
  const fmt = (v) => Number(v).toLocaleString({ de: 'de-DE', fr: 'fr-FR' }[app.lang] || 'en-US', { maximumFractionDigits: 2 });
  const pname = (p) => nm(meta?.props[p]) || '#' + p;
  const bonus = (b) => b.p ? `${b.off ? '+' + (Math.abs(b.off) < 5 ? fmt(b.off * 100) + ' %' : fmt(b.off)) : '×' + fmt(b.sc)} ${pname(b.p)}` : '';
  const desc = (s) => (app.lang === 'de' && s.dd) || (app.lang === 'fr' && s.df) || s.d || '';
  const clsNames = (mask) => meta.classes.filter((c) => mask & (1 << (c.id - 1))).map(nm).join(', ');
  const levels = (rs) => [...new Set(rs.map((r) => r.pl))].sort((a, z) => a - z).join(', ');
</script>

<div class="page sets">
  <h1 class="h">{tx('Runen-Sets', 'Rune sets', 'Ensembles de runes')}</h1>
  <p class="muted lead">{tx('In WildStar sind Sets Runen: Jede Set-Rune in einem Runenplatz deiner Ausrüstung bringt Set-Macht, ab genug Macht wirkt der Bonus. Im Ausrüster ausprobieren:', 'In WildStar, sets are runes: every set rune in a rune slot of your gear adds set power, and a bonus works once the power is high enough. Try them in the equipper:', 'Dans WildStar, les ensembles sont des runes. Essayez-les dans l’outil d’équipement :')} <a href="#/gear">{tx('Charakter-Ausrüster', 'Character equipper', 'Équipement')}</a></p>
  {#if err}<p class="muted">{err}</p>{/if}
  {#if meta}
    <input type="search" class="flt" placeholder={tx('Set suchen …', 'Search sets …', 'Rechercher …')} bind:value={q} />
    {#each sets as s (s.id)}
      <section class="set" class:sel={s.id === sel} id="set-{s.id}">
        <h2>{nm(s)} <span class="muted n">{s.runes.length} {tx('Runen', 'runes', 'runes')}{s.runes.length ? ' · ' + tx('Stufe', 'item level', 'niveau') + ' ' + levels(s.runes) : ''}{s.runes[0]?.cls ? ' · ' + clsNames(s.runes[0].cls) : ''}</span></h2>
        <div class="grid">
          <div class="bon">
            {#each s.b as b}
              <div class="b"><span class="pw">{b.pw}</span>
                {#if b.spell}<span><b>{nm(b.spell)}</b><span class="d">{desc(b.spell)}</span></span>{:else}<span>{bonus(b)}</span>{/if}
              </div>
            {/each}
          </div>
          <div class="rl">
            {#each s.runes.slice(0, 24) as r}
              <a href="#/items/{r.id}" class="r"><Icon name={r.i} size={22} q={r.q} /><span class="q{r.q}">{nm(r)}</span><small class="muted">{r.pl} · {tx('Macht', 'power', 'puiss.')} {r.sp}</small></a>
            {/each}
            {#if s.runes.length > 24}<span class="muted">+{s.runes.length - 24}</span>{/if}
          </div>
        </div>
      </section>
    {/each}
  {/if}
</div>

<style>
  .h { margin: 1.2rem 0 .2rem; font-size: 1.8rem; }
  .lead { margin: 0 0 1rem; max-width: 900px; }
  .flt { width: min(360px, 100%); margin-bottom: 1rem; }
  .set { border-top: 1px solid var(--line); padding: .8rem 0; }
  .set.sel h2 { color: var(--brand); }
  .set h2 { margin: 0 0 .5rem; font-size: 1.3rem; }
  .n { font-family: system-ui, sans-serif; font-size: .8rem; font-weight: 400; }
  .grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.5rem; }
  .b { display: flex; gap: .6rem; padding: .25rem 0; color: #5fb8d0; }
  .b b { color: #31fcf6; font-weight: 600; display: block; }
  .d { display: block; color: var(--text-2); font-size: .85rem; white-space: pre-line; }
  .pw { flex: none; width: 1.8rem; height: 1.8rem; display: grid; place-items: center; border: 1px solid var(--line); border-radius: 50%; color: var(--brand); font-family: var(--head); }
  .rl { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: .2rem .8rem; align-content: start; }
  .r { display: flex; gap: .4rem; align-items: center; min-width: 0; }
  .r span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .r small { margin-left: auto; flex: none; }
  @media (max-width: 800px) { .grid { grid-template-columns: 1fr; } }
</style>
