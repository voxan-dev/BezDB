<script>
  // LAS and AMP planner (#/las), first version: pick a class and level, put abilities into the eight LAS slots, spend
  // ability tier points, and pick AMPs within the AMP power. Rules as Bezgelor checks them (pipeline/build_las.py).
  // The plan is kept in this browser and can be shared as a link.
  import { D } from '../lib/base.js';
  import { app, nm } from '../lib/state.svelte.js';
  import { tx } from '../lib/i18n.js';
  import Icon from './Icon.svelte';
  import { encodeBuild, decodeBuild } from '../lib/gear.js';

  const KEY = 'bezdb.las';
  let data = $state(null);
  let err = $state(null);
  let p = $state(initial());
  let tab = $state('las');
  let tip = $state(null);
  let note = $state('');

  function initial() {
    const fromLink = decodeBuild(app.route.query.get('p') || '');
    if (fromLink) return fromLink;
    try { const o = JSON.parse(localStorage.getItem(KEY) || 'null'); if (o) return o; } catch { /* nothing saved */ }
    return { cls: 1, lvl: 50, las: [], tiers: {}, amps: [] };
  }
  fetch(`${D}data/las.json`, { cache: 'no-cache' }).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then((d) => (data = d)).catch((e) => (err = String(e.message || e)));

  $effect(() => { try { localStorage.setItem(KEY, JSON.stringify($state.snapshot(p))); } catch { /* storage blocked */ } });

  const CLASSES = [[1, 'Krieger', 'Warrior', 'Guerrier'], [2, 'Techpionier', 'Engineer', 'Ingénieur'], [3, 'Esper', 'Esper', 'Esper'],
    [4, 'Sanitäter', 'Medic', 'Toubib'], [5, 'Meuchler', 'Stalker', 'Rôdeur'], [7, 'Arkanschütze', 'Spellslinger', 'Arcanero']];
  const cl = $derived(data?.classes[p.cls]);
  const abil = $derived(Object.fromEntries((cl?.abilities || []).map((a) => [a.id, a])));
  const ampById = $derived(Object.fromEntries((cl?.amps || []).map((a) => [a.id, a])));
  const slotsOpen = $derived((data?.slotLevels || []).filter((l) => l <= p.lvl).length);
  const points = $derived(data ? data.points[p.lvl - 1] : 0);
  const spent = $derived(p.las.reduce((s, id) => s + tierCost(id, p.tiers[id] || 1), 0));
  const power = $derived(data && p.lvl >= data.ampPower.start ? Math.floor(data.ampPower.base + (p.lvl - data.ampPower.start) * data.ampPower.per) : 0);
  const used = $derived(p.amps.reduce((s, id) => s + (ampById[id]?.cost || 0), 0));

  function tierCost(id, tier) {
    return (abil[id]?.t || []).filter((t) => t.k <= tier).reduce((s, t) => s + t.c, 0);
  }
  function setClass(id) {
    p = { cls: id, lvl: p.lvl, las: [], tiers: {}, amps: [] };
  }
  function setLevel(v) {
    p.lvl = Math.min(50, Math.max(1, Math.round(v || 1)));
    // drop what the new level does not allow
    p.las = p.las.filter((id) => abil[id] && abil[id].lvl <= p.lvl).slice(0, slotsOpen);
    for (const id of Object.keys(p.tiers)) {
      let t = p.tiers[id];
      while (t > 1 && ((abil[id]?.t.find((x) => x.k === t)?.l || 0) > p.lvl)) t--;
      p.tiers[id] = t;
    }
    trimTiers();
    p.amps = validAmps(p.amps);
  }
  function trimTiers() {
    while (p.las.reduce((s, id) => s + tierCost(id, p.tiers[id] || 1), 0) > points) {
      const id = [...p.las].reverse().find((x) => (p.tiers[x] || 1) > 1);
      if (!id) break;
      p.tiers[id]--;
    }
  }
  function slotAbility(a) {
    if (a.lvl > p.lvl) return;
    if (p.las.includes(a.id)) { p.las = p.las.filter((x) => x !== a.id); return; }
    if (p.las.length >= slotsOpen) return flash(tx('Alle LAS-Plätze belegt.', 'All LAS slots are taken.', 'Tous les emplacements sont pris.'));
    p.las = [...p.las, a.id];
  }
  function setTier(id, t) {
    const old = p.tiers[id] || 1;
    p.tiers[id] = t;
    if (p.las.reduce((s, x) => s + tierCost(x, p.tiers[x] || 1), 0) > points) {
      p.tiers[id] = old;
      flash(tx('Nicht genug Fähigkeitspunkte.', 'Not enough ability points.', 'Pas assez de points.'));
    }
  }

  // ---- AMPs ----
  const catPower = (ids, cat, upTo) => ids.reduce((s, id) => { const a = ampById[id]; return a && a.cat === cat && a.tier <= upTo ? s + a.cost : s; }, 0);
  function tierOpen(ids, a) {
    const c = data.cats[a.cat];
    if (a.tier === 1) return true;
    if (a.tier === 2) return catPower(ids, a.cat, 1) >= c.t2;
    return catPower(ids, a.cat, 1) >= c.t2 && catPower(ids, a.cat, 2) >= c.t3;
  }
  function validAmps(ids) {
    let cur = ids.filter((id) => ampById[id]);
    for (;;) {
      const next = cur.filter((id) => { const a = ampById[id]; return (!a.req || cur.includes(a.req)) && tierOpen(cur.filter((x) => x !== id), a); });
      if (next.length === cur.length) break;
      cur = next;
    }
    while (cur.reduce((s, id) => s + ampById[id].cost, 0) > power) cur = validAmps(cur.slice(0, -1));
    return cur;
  }
  function canTake(a) {
    if (p.amps.includes(a.id)) return true;
    return (!a.req || p.amps.includes(a.req)) && tierOpen(p.amps, a) && used + a.cost <= power;
  }
  function toggleAmp(a) {
    if (p.amps.includes(a.id)) { p.amps = validAmps(p.amps.filter((x) => x !== a.id)); return; }
    if (!canTake(a)) return flash(a.req && !p.amps.includes(a.req) ? tx('Erst das vorherige AMP wählen.', 'Take the AMP before it first.', 'Prenez d’abord l’AMP précédent.')
      : used + a.cost > power ? tx('Nicht genug AMP-Kraft.', 'Not enough AMP power.', 'Pas assez de puissance AMP.') : tx('Diese Stufe ist noch gesperrt.', 'This tier is still locked.', 'Ce rang est encore verrouillé.'));
    p.amps = [...p.amps, a.id];
  }
  const byCat = $derived.by(() => {
    const out = {};
    for (const a of cl?.amps || []) ((out[a.cat] ||= { 1: [], 2: [], 3: [] })[a.tier] ||= []).push(a);
    for (const c of Object.values(out)) for (const t of Object.values(c)) t.sort((x, y) => x.row - y.row || x.col - y.col);
    return out;
  });

  let timer;
  function flash(m) { note = m; clearTimeout(timer); timer = setTimeout(() => (note = ''), 2500); }
  async function share() {
    const url = `${location.origin}${location.pathname}#/las?p=${encodeBuild($state.snapshot(p))}`;
    try { await navigator.clipboard.writeText(url); flash(tx('Link kopiert.', 'Link copied.', 'Lien copié.')); } catch { flash(url); }
  }
  const desc = (o) => (app.lang === 'de' && o.dd) || (app.lang === 'fr' && o.df) || o.d || '';
</script>

<div class="page las">
  <h1 class="h">{tx('LAS- & AMP-Planer', 'LAS & AMP planner', 'Planificateur LAS & AMP')} <span class="beta">{tx('erste Fassung', 'first version', 'première version')}</span></h1>
  {#if err}<p class="muted">{tx('Daten fehlen', 'Data missing', 'Données manquantes')}: {err}</p>{/if}
  {#if data && cl}
    <div class="bar">
      <div class="cls" role="group">
        {#each CLASSES as [id, de, en, fr]}<button class:on={p.cls === id} onclick={() => setClass(id)}>{tx(de, en, fr)}</button>{/each}
      </div>
      <label class="lv">{tx('Stufe', 'Level', 'Niveau')} <input type="range" min="1" max="50" value={p.lvl} oninput={(e) => setLevel(Number(e.currentTarget.value))} /><b>{p.lvl}</b></label>
      <button class="btn" onclick={share}>{tx('Link teilen', 'Share link', 'Partager')}</button>
      {#if note}<span class="note">{note}</span>{/if}
    </div>
    <div class="tabs">
      <button class:on={tab === 'las'} onclick={() => (tab = 'las')}>LAS <small>{spent}/{points} {tx('Punkte', 'points', 'points')}</small></button>
      <button class:on={tab === 'amp'} onclick={() => (tab = 'amp')}>AMP <small>{used}/{power} {tx('Kraft', 'power', 'puissance')}</small></button>
    </div>

    {#if tab === 'las'}
      <div class="lasbar">
        {#each Array(8) as _, i}
          {@const a = abil[p.las[i]]}
          <div class="ls" class:locked={i >= slotsOpen}>
            {#if a}
              <button class="lb" onclick={() => slotAbility(a)} onmouseenter={() => (tip = a)} onmouseleave={() => (tip = null)} title={nm(a)}><Icon name={a.i} size={48} /></button>
              <div class="tiers">
                {#each Array(9) as _, k}
                  {@const t = k + 1}
                  {@const tr = a.t.find((x) => x.k === t)}
                  <button class="pip" class:on={(p.tiers[a.id] || 1) >= t} class:big={tr?.c > 1} disabled={t > 1 && (!tr || tr.l > p.lvl)}
                    onclick={() => setTier(a.id, t)} title={t === 1 ? tx('Grundstufe', 'Base', 'Base') : `${tx('Stufe', 'Tier', 'Rang')} ${t - 1} · ${tr?.c} ${tx('Punkt(e)', 'point(s)', 'point(s)')} · ${tx('ab Stufe', 'from level', 'dès niv.')} ${tr?.l}`}></button>
                {/each}
              </div>
            {:else}
              <div class="lb empty">{i >= slotsOpen ? tx('ab', 'lvl', 'niv.') + ' ' + data.slotLevels[i] : ''}</div>
            {/if}
          </div>
        {/each}
      </div>
      <div class="cols">
        <div class="ab">
          {#each cl.abilities as a}
            <button class="ai" class:on={p.las.includes(a.id)} class:off={a.lvl > p.lvl} onclick={() => slotAbility(a)} onmouseenter={() => (tip = a)} onmouseleave={() => (tip = null)}>
              <Icon name={a.i} size={34} /><span>{nm(a)}</span><small class="muted">{a.lvl}</small>
            </button>
          {/each}
        </div>
        <div class="tip">
          {#if tip}
            <h3>{nm(tip)}</h3>
            <p class="muted">{tx('Ab Stufe', 'From level', 'Dès le niveau')} {tip.lvl}{tip.cd ? ' · ' + tx('Abklingzeit', 'Cooldown', 'Recharge') + ' ' + tip.cd + ' s' : ''}{tip.ct ? ' · ' + tx('Zauberzeit', 'Cast', 'Incantation') + ' ' + tip.ct + ' s' : ''}</p>
            <p class="d">{desc(tip)}</p>
            {#each tip.t.filter((t) => desc(t)) as t}<p class="d tb"><b>{tx('Stufe', 'Tier', 'Rang')} {t.k - 1}:</b> {desc(t)}</p>{/each}
          {:else}
            <p class="muted">{tx('Fähigkeit anklicken, um sie in die Leiste zu legen; nochmal klicken nimmt sie heraus. Die Punkte unter einer Fähigkeit sind ihre Stufen (große Punkte kosten 5).', 'Click an ability to put it on the bar; click again to take it off. The dots under an ability are its tiers (big dots cost 5).', 'Cliquez une capacité pour la placer ; les points sont ses rangs.')}</p>
          {/if}
        </div>
      </div>
    {:else}
      <div class="amps">
        {#each Object.entries(data.cats) as [cid, c]}
          <section class="cat c{cid}">
            <h3>{nm(c)} <small class="muted">{catPower(p.amps, Number(cid), 3)}</small></h3>
            {#each [1, 2, 3] as t}
              <div class="tier" class:locked={t > 1 && !tierOpen(p.amps, { cat: Number(cid), tier: t })}>
                <div class="th">{tx('Stufe', 'Tier', 'Rang')} {t}{t === 2 ? ` (${c.t2})` : t === 3 ? ` (${c.t3})` : ''}</div>
                {#each byCat[cid]?.[t] || [] as a}
                  <button class="amp" class:on={p.amps.includes(a.id)} class:no={!canTake(a)} onclick={() => toggleAmp(a)}
                    onmouseenter={() => (tip = a)} onmouseleave={() => (tip = null)}>
                    <span>{nm(a)}</span><small>{a.cost}</small>
                  </button>
                {/each}
              </div>
            {/each}
          </section>
        {/each}
      </div>
      {#if tip}<div class="tip float"><h3>{nm(tip)}</h3>{#if tip.unlock}<p class="muted">{tx('Muss erst freigeschaltet werden', 'Needs to be unlocked first', 'Doit être débloqué')}: <a href="#/items/{tip.unlock}">#{tip.unlock}</a></p>{/if}<p class="d">{desc(tip)}</p></div>{/if}
    {/if}
  {/if}
</div>

<style>
  .h { margin: 1.2rem 0 .6rem; font-size: 1.8rem; }
  .beta { font-family: system-ui, sans-serif; font-size: .75rem; color: var(--brand); border: 1px solid var(--brand); padding: .1rem .4rem; border-radius: var(--r); vertical-align: middle; }
  .bar { display: flex; flex-wrap: wrap; gap: 1rem; align-items: center; margin-bottom: .8rem; }
  .cls { display: flex; flex-wrap: wrap; gap: .25rem; }
  .cls button, .tabs button { background: var(--surface-2); border: 1px solid var(--line); color: var(--text-2); padding: .4rem .7rem; border-radius: var(--r); cursor: pointer; }
  .cls button.on, .tabs button.on { border-color: var(--brand); color: var(--text); }
  .lv { display: flex; gap: .5rem; align-items: center; color: var(--text-2); }
  .lv b { font-family: var(--head); font-size: 1.2rem; color: var(--brand); min-width: 2ch; }
  .note { color: var(--brand); }
  .tabs { display: flex; gap: .3rem; margin-bottom: .8rem; }
  .tabs small { color: var(--muted); margin-left: .3rem; }
  .lasbar { display: grid; grid-template-columns: repeat(8, minmax(0, 1fr)); gap: 8px; background: linear-gradient(#2b2a27, #1d1c1a); border: 2px solid #4a463f; border-radius: 8px; padding: 10px; margin-bottom: 1rem; }
  .ls { display: grid; justify-items: center; gap: 4px; }
  .lb { width: 56px; height: 56px; padding: 0; display: grid; place-items: center; background: #0b2229; border: 2px solid #3f4a4c; border-radius: 6px; cursor: pointer; }
  .lb.empty { color: var(--muted); font-size: .7rem; cursor: default; }
  .locked .lb { opacity: .4; }
  .tiers { display: flex; gap: 2px; }
  .pip { width: 7px; height: 7px; padding: 0; border-radius: 50%; border: 1px solid #5fb8d0; background: none; cursor: pointer; }
  .pip.big { width: 10px; height: 10px; }
  .pip.on { background: #31fcf6; border-color: #31fcf6; }
  .pip:disabled { opacity: .25; cursor: default; }
  .cols { display: grid; grid-template-columns: minmax(0, 1.4fr) minmax(260px, 1fr); gap: 1.2rem; }
  .ab { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 4px; align-content: start; }
  .ai { display: flex; gap: .5rem; align-items: center; text-align: left; background: var(--surface-1); border: 1px solid var(--line-soft); color: var(--text); padding: .3rem; border-radius: var(--r); cursor: pointer; }
  .ai span { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .ai.on { border-color: var(--brand); }
  .ai.off { opacity: .4; cursor: default; }
  .tip { background: rgba(3, 14, 17, .9); border: 1px solid #1f5966; border-radius: 4px; padding: .7rem .9rem; color: #39b5d4; align-self: start; position: sticky; top: 80px; }
  .tip h3 { margin: 0 0 .2rem; color: #e9f6f8; }
  .tip .d { white-space: pre-line; color: #8fd8ea; margin: .4rem 0; }
  .tip .tb b { color: #31fcf6; }
  .tip.float { position: fixed; right: 1rem; bottom: 1rem; max-width: 380px; z-index: 50; }
  .amps { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
  .cat { background: var(--surface-1); border: 1px solid var(--line); border-radius: 6px; padding: .5rem; }
  .cat h3 { margin: 0 0 .4rem; font-size: 1.05rem; display: flex; justify-content: space-between; }
  .c1 h3 { color: #f0c94a; } .c2 h3 { color: #62e06a; } .c3 h3 { color: #ff6a5a; } .c4 h3 { color: #e0a24a; } .c5 h3 { color: #ff9a5a; } .c6 h3 { color: #a8e07a; }
  .tier { border-top: 1px solid var(--line-soft); padding: .3rem 0; display: flex; flex-wrap: wrap; gap: 3px; }
  .tier.locked { opacity: .55; }
  .th { width: 100%; font-size: .75rem; color: var(--muted); }
  .amp { display: flex; gap: .4rem; align-items: center; background: var(--surface-2); border: 1px solid var(--line); color: var(--text-2); font-size: .8rem; padding: .25rem .45rem; border-radius: 3px; cursor: pointer; }
  .amp small { color: var(--brand); }
  .amp.on { border-color: #31fcf6; color: #e9f6f8; background: #0d3a44; }
  .amp.no:not(.on) { opacity: .5; }
  @media (max-width: 900px) { .cols { grid-template-columns: 1fr; } .amps { grid-template-columns: 1fr 1fr; } .lasbar { grid-template-columns: repeat(4, 1fr); } }
  @media (max-width: 560px) { .amps { grid-template-columns: 1fr; } }
</style>
