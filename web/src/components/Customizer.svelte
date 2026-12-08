<script>
  import { D } from '../lib/base.js';
  import { app, nm } from '../lib/state.svelte.js';
  import { decode, encode } from '../lib/charcode.js';
  import { t, L, num, tx } from '../lib/i18n.js';
  import Money from './Money.svelte';
  const preview = import('./Preview3D.svelte'); // three.js: only loaded here

  const de = $derived(app.lang === 'de');
  let data = $state(null);
  fetch(D + 'data/customizer.json').then((r) => r.json()).then((d) => { data = d; if (!char) reset(); });

  let input = $state(app.route.query.get('code') || '');
  let char = $state(null);       // {version, race, gender, faction, labels, sliders}
  let error = $state('');
  let code = $state('');
  let copied = $state(false);
  let raw = $state(null);
  let face = $state({});
  // creation outfits (preview only): class and gear set 0-2, null = none
  const CLASSES = [[1, 'Warrior', 'Krieger', 'Guerrier'], [2, 'Engineer', 'Techniker', 'Ingénieur'], [3, 'Esper', 'Esper', 'Esper'], [4, 'Medic', 'Sanitäter', 'Toubib'], [5, 'Stalker', 'Meuchler', 'Rôdeur'], [7, 'Spellslinger', 'Arkanschütze', 'Arcanero']];
  let cls = $state(1);
  let tier = $state(null);
  const outfit = $derived(tier === null ? null : [cls, tier]);         // face slider values by CustomizationParameter id (preview only)

  // one control per slider parameter (several bones can share one, e.g. left and right eye)
  const faceParams = $derived.by(() => {
    const seen = new Map();
    for (const s of (data && key ? data.sliders[key] : null) || []) if (s.pid != null && !seen.has(s.pid)) seen.set(s.pid, s.param);
    return [...seen.entries()];
  });
  $effect(() => { key; face = {}; });

  const ERR = {
    base64: { de: 'Das ist kein gültiger Code (Base64).', en: 'Not a valid code (base64).', fr: 'Code invalide (base64).' },
    zlib: { de: 'Der Code ist beschädigt oder unvollständig.', en: 'The code is damaged or incomplete.', fr: 'Le code est endommagé ou incomplet.' },
    magic: { de: 'Das ist kein Charakter-Code.', en: 'This is not a character code.', fr: 'Ce n’est pas un code de personnage.' },
  };

  function reset() {
    const race = 1;
    char = { version: 2, race, gender: 0, faction: 167, labels: {}, sliders: [] };
    fillDefaults();
  }

  const key = $derived(char ? `${char.race}-${char.gender}` : '');
  const opts = $derived(data && char ? data.options[key] || {} : {});
  // labels that apply: options exist and the label is not tied to the other faction
  const labelIds = $derived(Object.keys(opts).map(Number)
    .filter((l) => data.labels[l] && (!data.labels[l].faction || data.labels[l].faction === char.faction) && l !== 26 && l !== 27)
    .sort((a, b) => data.labels[a].order - data.labels[b].order));

  function fillDefaults() {
    if (!data || !char) return;
    const o = data.options[`${char.race}-${char.gender}`] || {};
    const next = {};
    for (const [l, vals] of Object.entries(o)) {
      const lab = data.labels[l];
      if (!lab || +l === 26 || +l === 27 || (lab.faction && lab.faction !== char.faction)) continue;
      next[l] = vals.includes(char.labels[l]) ? char.labels[l] : vals[0];
    }
    char.labels = next;
  }

  async function load() {
    error = '';
    try {
      const d = await decode(input);
      raw = d;
      char = { version: d.version, race: d.race, gender: d.gender, faction: d.faction, labels: { ...d.labels }, sliders: d.sliders };
    } catch (e) {
      error = L(ERR[e.message]) || e.message;
    }
  }
  if (input) load();

  $effect(() => {
    if (!char) return;
    const snapshot = $state.snapshot(char);
    encode(snapshot).then((c) => (code = c));
  });

  function setRace(r) {
    const combos = data.races[r].combos;
    char.race = r;
    if (!combos.some(([g, f]) => g === char.gender && f === char.faction)) [char.gender, char.faction] = combos[0];
    fillDefaults();
  }
  function setGender(g) { char.gender = g; fillDefaults(); }
  function setFaction(f) {
    char.faction = f;
    const ok = Object.entries(data.races).filter(([, r]) => r.combos.some(([, ff]) => ff === f));
    if (!ok.some(([id]) => +id === char.race)) char.race = +ok[0][0];
    fillDefaults();
  }
  function step(l, dir) {
    const vals = opts[l];
    const i = vals.indexOf(char.labels[l]);
    char.labels[l] = vals[(i + dir + vals.length) % vals.length];
  }
  function randomize() {
    for (const l of labelIds) { const v = opts[l]; char.labels[l] = v[Math.floor(Math.random() * v.length)]; }
  }
  async function copy() {
    await navigator.clipboard.writeText(code);
    copied = true;
    setTimeout(() => (copied = false), 1500);
  }
  // Humans of the Dominion are called Cassians
  const CASSIAN = { n: 'Cassian', nd: 'Cassianer', nf: 'Cassien' };
  const raceName = (id) => {
    const r = data.races[id];
    if (!r) return '#' + id;
    if (+id === 1 && char?.faction === 166) return nm(CASSIAN);
    return nm(char?.gender === 1 ? r.female : r.male);
  };
  const allowed = (r, g, f) => data.races[r]?.combos.some(([gg, ff]) => gg === g && ff === f);
</script>

<div class="page">
  <div class="head">
    <h1>{tx('Charakter-Customizer', 'Character customizer', 'Création de personnage')}</h1>
    <p class="muted">{tx(
      'Füge einen Code aus dem Spiel ein („Charakter-Anpassungscode“) oder stelle einen neuen Charakter zusammen. Den fertigen Code kopierst du zurück ins Spiel und klickst dort „Charakter aktualisieren“.',
      'Paste a code from the game (“Character Customization Code”) or build a new character. Copy the result back into the game and click “Update Character”.',
      'Colle un code du jeu (« Code de personnalisation du personnage ») ou crée un nouveau personnage. Recopie ensuite le code dans le jeu et clique sur « Mettre à jour le personnage ».')}</p>
  </div>

  <section class="card paste">
    <input type="text" bind:value={input} placeholder="eNrj…" spellcheck="false" onkeydown={(e) => e.key === 'Enter' && load()} />
    <button class="btn primary" onclick={load} disabled={!input.trim()}>{tx('Code lesen', 'Read code', 'Lire le code')}</button>
    <button class="btn" onclick={() => { input = ''; raw = null; error = ''; reset(); }}>{tx('Neu', 'New', 'Nouveau')}</button>
    {#if error}<p class="err">{error}</p>{/if}
  </section>

  {#if data && char}
    <div class="grid">
      <div class="col">
      <section class="card base">
        <h2>{tx('Grundlage', 'Basics', 'Bases')}</h2>
        <div class="seg">
          {#each Object.entries(data.factions) as [f, v]}
            <button class:on={char.faction === +f} onclick={() => setFaction(+f)}>{nm(v)}</button>
          {/each}
        </div>
        <div class="seg">
          <button class:on={char.gender === 0} disabled={!allowed(char.race, 0, char.faction)} onclick={() => setGender(0)}>{tx('Männlich', 'Male', 'Masculin')}</button>
          <button class:on={char.gender === 1} disabled={!allowed(char.race, 1, char.faction)} onclick={() => setGender(1)}>{tx('Weiblich', 'Female', 'Féminin')}</button>
        </div>
        <div class="races">
          {#each Object.keys(data.races) as r}
            {@const ok = data.races[r].combos.some(([, f]) => f === char.faction)}
            <button class="race" class:on={char.race === +r} disabled={!ok} onclick={() => setRace(+r)}>{raceName(r)}</button>
          {/each}
        </div>
        <button class="btn shuffle" onclick={randomize}>🎲 {tx('Zufällig', 'Randomize', 'Aléatoire')}</button>
      </section>
      <section class="card out">
        <h2>{tx('Dein Code', 'Your code', 'Ton code')}</h2>
        <div class="summary">{nm(data.factions[char.faction])} · {raceName(char.race)} · {char.gender ? (tx('weiblich', 'female', 'féminin')) : (tx('männlich', 'male', 'masculin'))}</div>
        <textarea readonly rows="4" value={code} onfocus={(e) => e.currentTarget.select()}></textarea>
        <div class="row">
          <button class="btn primary" onclick={copy}>{copied ? t('copied') : t('copy')}</button>
          <a class="btn" href="#/customizer?code={encodeURIComponent(code)}">{tx('Link', 'Link', 'Lien')}</a>
        </div>
        {#if raw}
          <details class="tech">
            <summary>{tx('Technische Ansicht', 'Technical view', 'Vue technique')}</summary>
            <p class="mono">{raw.raw.join(' ')}</p>
            {#if raw.extra}<p class="err">{tx(`${raw.extra} unbekannte Werte am Ende.`, `${raw.extra} unknown values at the end.`, `${raw.extra} valeurs inconnues à la fin.`)}</p>{/if}
          </details>
        {/if}
      </section>
      </div>

      <section class="card preview">
        <h2>{tx('Vorschau', 'Preview', 'Aperçu')}</h2>
        {#await preview}<p class="muted">{t('loading')}</p>{:then mod}{@const P = mod.default}<P race={char.race} gender={char.gender} labels={char.labels} {face} {outfit} />
        <div class="outfit">
          <label class="muted small">{tx('Rüstung (nur Vorschau)', 'Armor (preview only)', 'Armure (aperçu seulement)')}
            <select bind:value={cls}>{#each CLASSES as [id, en, dn, fn]}<option value={id}>{tx(dn, en, fn)}</option>{/each}</select>
          </label>
          <div class="tiers">
            <button class:on={tier === null} onclick={() => (tier = null)}>{tx('Keine', 'None', 'Aucune')}</button>
            {#each [0, 1, 2] as k}<button class:on={tier === k} onclick={() => (tier = k)}>{tx('Stufe', 'Tier', 'Palier')} {k + 1}</button>{/each}
          </div>
        </div>{/await}
      </section>

      <section class="card opts">
        <h2>{tx('Aussehen', 'Appearance', 'Apparence')}</h2>
        {#each labelIds as l}
          {@const vals = opts[l]}
          {@const idx = vals.indexOf(char.labels[l])}
          <div class="opt">
            <span class="lab">{nm(data.labels[l])}</span>
            <button class="arrow" onclick={() => step(l, -1)} aria-label="−">‹</button>
            <input type="range" min="0" max={vals.length - 1} value={Math.max(0, idx)} oninput={(e) => (char.labels[l] = vals[+e.currentTarget.value])} />
            <button class="arrow" onclick={() => step(l, 1)} aria-label="+">›</button>
            <span class="val">{idx + 1} / {vals.length}</span>
          </div>
        {/each}
        {#if faceParams.length}
          <h2 class="sub">{tx('Gesichtsregler', 'Face sliders', 'Curseurs du visage')} <span class="tag">{tx('nur Vorschau', 'preview only', 'aperçu seulement')}</span></h2>
          <p class="muted small">{tx('Die Regler formen nur die Vorschau. In den Code kommen sie noch nicht, weil das Format der Gesichtswerte im Code noch nicht geprüft ist.', 'These sliders only shape the preview. They are not written to the code yet, because the format of face values in the code is not verified.', 'Ces curseurs ne modifient que l’aperçu. Ils ne sont pas encore écrits dans le code, car le format des valeurs du visage n’est pas vérifié.')}</p>
          {#each faceParams as [pid, param]}
            <div class="opt">
              <span class="lab">{param ? nm(param) : `#${pid}`}</span>
              <span></span>
              <input type="range" min="-1" max="1" step="0.02" value={face[pid] || 0} oninput={(e) => (face = { ...face, [pid]: +e.currentTarget.value })} />
              <span></span>
              <span class="val">{Math.round((face[pid] || 0) * 100)}</span>
            </div>
          {/each}
          <button class="btn small-btn" onclick={() => (face = {})}>{tx('Gesicht zurücksetzen', 'Reset face', 'Réinitialiser le visage')}</button>
        {/if}
        {#if char.sliders.length}
          <p class="muted small">{tx(`${char.sliders.length} Gesichtsregler im Code (werden übernommen).`, `${char.sliders.length} face sliders in the code (kept as they are).`, `${char.sliders.length} curseurs du visage dans le code (conservés tels quels).`)}</p>
        {/if}
      </section>


    </div>
  {:else}
    <p class="muted">{t('loading')}</p>
  {/if}
</div>

<style>
  .head { margin: 2rem 0 1.2rem; max-width: 760px; }
  h1 { margin: 0 0 .4rem; font-size: 1.9rem; }
  h2 { font-size: .8rem; text-transform: uppercase; letter-spacing: .12em; color: var(--muted); margin: 0 0 .9rem; font-weight: 600; }
  .paste { display: flex; flex-wrap: wrap; gap: .6rem; align-items: center; margin-bottom: 1.2rem; }
  .paste input { flex: 1 1 320px; font-family: var(--mono); font-size: .85rem; }
  .err { color: #ff8a8a; flex-basis: 100%; margin: .2rem 0 0; font-size: .9rem; }
  .grid { display: grid; grid-template-columns: 320px minmax(0, 1fr) 400px; gap: 1.2rem; align-items: start; }
  .col { display: grid; gap: 1.2rem; }
  .preview { position: sticky; top: 1rem; }
  .outfit { display: flex; flex-wrap: wrap; gap: .6rem; align-items: center; justify-content: space-between; margin-top: .7rem; }
  .outfit label { display: flex; gap: .5rem; align-items: center; }
  .tiers { display: flex; gap: .3rem; }
  .tiers button { border: 1px solid var(--line); background: var(--surface-2); color: var(--text-2); border-radius: 3px; padding: .3rem .6rem; cursor: pointer; font-size: .82rem; }
  .tiers button.on { color: var(--accent); border-color: var(--accent); }
  h2.sub { margin-top: 1.4rem; display: flex; align-items: center; gap: .5rem; }
  .tag { text-transform: none; letter-spacing: 0; font-size: .72rem; color: var(--accent); border: 1px solid color-mix(in srgb, var(--accent) 50%, transparent); border-radius: 999px; padding: .05rem .5rem; }
  .small-btn { margin-top: .6rem; font-size: .82rem; }
  .seg { display: flex; background: var(--surface-2); border: 1px solid var(--line); border-radius: var(--r); padding: 3px; margin-bottom: .7rem; }
  .seg button { flex: 1; border: 0; background: none; color: var(--text-2); padding: .5rem; border-radius: var(--r); cursor: pointer; }
  .seg button.on { background: var(--violet); color: #120b2b; font-weight: 600; }
  .seg button:disabled, .race:disabled { opacity: .3; cursor: not-allowed; }
  .races { display: grid; grid-template-columns: 1fr 1fr; gap: .45rem; margin-bottom: .9rem; }
  .race { background: var(--surface-2); border: 1px solid var(--line); color: var(--text-2); border-radius: var(--r); padding: .6rem; cursor: pointer; }
  .race.on { border-color: var(--violet); color: var(--text); background: color-mix(in srgb, var(--violet) 16%, var(--surface-2)); }
  .shuffle { width: 100%; }
  .opt { display: grid; grid-template-columns: minmax(120px, 1fr) 28px 2fr 28px 56px; align-items: center; gap: .5rem; padding: .35rem 0; border-bottom: 1px solid var(--line-soft); }
  .opt:last-of-type { border-bottom: 0; }
  .lab { color: var(--text-2); }
  .arrow { width: 28px; height: 28px; border-radius: 3px; border: 1px solid var(--line); background: var(--surface-2); color: var(--text); cursor: pointer; }
  input[type=range] { width: 100%; accent-color: var(--violet); padding: 0; border: 0; background: none; box-shadow: none; }
  .val { text-align: right; font-variant-numeric: tabular-nums; color: var(--muted); font-size: .85rem; }
  .summary { margin-bottom: .6rem; color: var(--text-2); }
  textarea { width: 100%; resize: vertical; background: var(--surface-2); color: var(--accent); border: 1px solid var(--line); border-radius: var(--r); padding: .6rem; font-family: var(--mono); font-size: .8rem; word-break: break-all; }
  .row { display: flex; gap: .5rem; margin-top: .6rem; }
  .row .btn { text-decoration: none; }
  .tech { margin-top: 1rem; font-size: .82rem; color: var(--muted); }
  .tech summary { cursor: pointer; }
  .mono { font-family: var(--mono); word-break: break-all; }
  .small { font-size: .85rem; margin-top: .8rem; }
  @media (max-width: 1100px) { .grid { grid-template-columns: 1fr; } }
</style>
