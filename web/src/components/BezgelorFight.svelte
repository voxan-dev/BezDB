<script>
  // Creature page: how the Bezgelor private server runs this boss fight (its encounter script), not the original
  // game. Data: pipeline/build_encounters.py -> data/encounters/index.json (English creature name -> fights) and
  // data/encounters/<instance>.json. Phases, a timeline of the casts with a fight-length slider, the abilities with
  // their telegraphs, and a note where the fight has its own server code that the data cannot show.
  import { D } from '../lib/base.js';
  import { app, nm } from '../lib/state.svelte.js';
  import { tx, num } from '../lib/i18n.js';

  let { d } = $props();

  let index = null;
  const files = new Map();
  const get = (path) => fetch(D + 'data/encounters/' + path, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null);

  let fights = $state([]);   // [{ inst, e }]
  let pick = $state(0);
  let diff = $state('normal');
  let dur = $state(240);     // fight length in seconds (health falls evenly)
  let intr = $state(8);      // shield cycle: seconds until the group gets the interrupt through

  async function load(name) {
    index ||= get('index.json').then((x) => x || {});
    const hits = (await index)[(name || '').trim().toLowerCase()] || [];
    const out = [];
    for (const [slug, id] of hits) {
      if (!files.has(slug)) files.set(slug, get(slug + '.json'));
      const inst = await files.get(slug);
      if (inst?.encounters?.[id]) out.push({ inst, e: inst.encounters[id] });
    }
    fights = out;
    pick = 0;
  }
  $effect(() => { load(d.n); });

  const f = $derived(fights[pick] || null);
  const e = $derived(f?.e);
  const hasVet = $derived(!!e && !!(e.hp?.veteran || e.lvl?.veteran || e.boss?.veteran));
  $effect(() => {
    // a veteran creature page opens on the veteran fight
    if (!e) return;
    diff = hasVet && d.is_veteran === 't' ? 'veteran' : 'normal';
    dur = e.enrage?.ms ? Math.min(600, Math.round(e.enrage.ms / 1000 * 0.8 / 10) * 10) : e.role === 'miniboss' ? 90 : 240;
  });

  // ---- helpers ----
  const isDiffMap = (x) => x && typeof x === 'object' && !Array.isArray(x) && !x.t && ('normal' in x || 'veteran' in x);
  const rv = (x) => (isDiffMap(x) ? (x[diff] !== undefined ? x[diff] : x.normal) : x);
  const inDiff = (o) => !o || o.diff == null || o.diff === diff || (Array.isArray(o.diff) && o.diff.includes(diff));
  const sec = (ms) => {
    if (ms == null) return '–';
    const s = Math.round(ms / 100) / 10;
    return s >= 60 ? `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')} min` : `${num(s)} s`;
  };
  const clock = (s) => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')}`;

  const TARGET = {
    random_player: ['zufälliger Spieler', 'random player', 'joueur au hasard'],
    self: ['um sich selbst', 'around itself', 'autour de lui'],
    target: ['aktuelles Ziel (Tank)', 'current target (tank)', 'cible actuelle (tank)'],
    random_other: ['zufälliger Spieler außer dem Tank', 'random player other than the tank', 'joueur au hasard sauf le tank'],
    all_players: ['alle Spieler', 'all players', 'tous les joueurs'],
    farthest: ['entferntester Spieler', 'farthest player', 'joueur le plus éloigné'],
  };
  const tgt = (x) => { const v = rv(x); const l = TARGET[v]; return l ? tx(...l) : v || ''; };
  const PROV = {
    derived: ['Spieldaten', 'game data', 'données du jeu', 'Direkt aus den Tabellen des Spielclients abgeleitet', 'Derived from the game client’s tables', 'Tiré des tables du client'],
    reference: ['belegt', 'sourced', 'sourcé', 'Aus Guides, Videos oder Patchnotes der Originalzeit', 'From guides, videos or patch notes of the original game', 'D’après guides, vidéos ou notes de l’époque'],
    guess: ['geschätzt', 'estimated', 'estimé', 'Von den Bezgelor-Entwicklern geschätzt (kein Beleg gefunden)', 'Estimated by the Bezgelor developers (no source found)', 'Estimé par les développeurs de Bezgelor'],
  };
  const ROUTE = { dungeon: 'dungeons', adventure: 'adventures', expedition: 'shiphands', raid: 'raids' };
  const ROLE = { boss: ['Boss', 'Boss', 'Boss'], miniboss: ['Miniboss', 'Miniboss', 'Mini-boss'], trash: ['Gegnergruppe', 'Trash', 'Groupe'] };

  const nameOf = (r) => (r ? nm(r) || r.n : '');
  const phaseName = (id) => `${tx('Phase', 'Phase', 'Phase')} ${id}`;

  // one script action as text (with links for spells and creatures)
  function act(a) {
    if (!a) return null;
    if (isDiffMap(a)) return act(rv(a));
    if (a.spawn) {
      const n = a.count > 1 ? `${a.count}× ` : '';
      return { pre: tx(`ruft ${n}`, `summons ${n}`, `invoque ${n}`), ref: rv(a.spawn), post: a.attack ? tx(' herbei, die sofort angreifen', ' that attack at once', ' qui attaquent aussitôt') : tx(' herbei', '', '') };
    }
    if (a.cast) return { pre: tx('wirkt ', 'casts ', 'lance '), ref: rv(a.cast), post: a.target ? ` (${tgt(a.target)})` : '' };
    if (a.yell) return { pre: tx('ruft: ', 'yells: ', 'crie : ') + '„' + a.yell + '“' };
    if (a.fixate) return { pre: tx(`fixiert ${tgt(a.target || a.fixate)} für ${sec(a.ms)}`, `fixates ${tgt(a.target || a.fixate)} for ${sec(a.ms)}`, `fixe ${tgt(a.target || a.fixate)} pendant ${sec(a.ms)}`) };
    if (a.interrupt_armor != null) return { pre: tx(`Unterbrechungsrüstung ${a.interrupt_armor}`, `interrupt armor ${a.interrupt_armor}`, `armure d’interruption ${a.interrupt_armor}`) };
    if (a.threat_reset) return { pre: tx('setzt die Bedrohung zurück', 'resets threat', 'réinitialise la menace') };
    if (a.despawn) return { pre: tx('entfernt seine Helfer', 'removes its helpers', 'retire ses aides') };
    if (a.push) return { pre: tx('stößt die Gruppe zurück', 'knocks the group back', 'repousse le groupe') };
    if (a.hurt) return { pre: a.amount >= 1e7 ? tx('tötet alle Spieler', 'kills every player', 'tue tous les joueurs') : tx(`fügt ${num(a.amount)} Schaden zu`, `deals ${num(a.amount)} damage`, `inflige ${num(a.amount)} dégâts`) };
    if (a.damage_scale != null) return { pre: tx(`Schadensfaktor wird ${num(a.damage_scale)}`, `damage scale becomes ${num(a.damage_scale)}`, `facteur de dégâts : ${num(a.damage_scale)}`) };
    return null;
  }
  const acts = (lst) => (lst || []).map(act).filter(Boolean);

  // ---- phases and casts over the fight (health falls evenly over the chosen fight length) ----
  function simulate(enc, durMs) {
    const phases = (enc.phases?.length ? enc.phases : [{ id: 1, hb: 100 }]).filter(inDiff);
    const segs = [];
    if (phases.length) {
      const entered = new Set();
      const health = phases.slice(1).map((p) => ({ p, hb: Number(rv(p.hb)) })).filter((x) => Number.isFinite(x.hb) && x.hb >= 0);
      let timers = [];
      const enter = (p, t) => {
        entered.add(String(p.id)); segs.push({ id: p.id, start: t });
        timers = [];
        if (p.after) { const to = phases.find((q) => String(q.id) === String(p.after.to)); if (to) timers.push({ t: t + Number(p.after.ms), p: to }); }
      };
      enter(phases[0], 0);
      let hpT = 0;
      for (let guard = 0; guard < 50; guard++) {
        const pend = health.filter((x) => !entered.has(String(x.p.id)));
        const nextHp = pend.length ? Math.max(hpT, Math.min(...pend.map((x) => (100 - x.hb) / 100 * durMs))) : Infinity;
        const nextTm = timers.filter((x) => !entered.has(String(x.p.id))).sort((a, b) => a.t - b.t)[0];
        const tT = nextTm ? nextTm.t : Infinity;
        if (Math.min(nextHp, tT) >= durMs) break;
        if (tT <= nextHp) { enter(nextTm.p, tT); continue; }
        hpT = nextHp;
        const hp = 100 - (nextHp / durMs) * 100;
        const reached = pend.filter((x) => x.hb >= hp - 1e-6);
        if (!reached.length) break;
        const deepest = reached.reduce((a, b) => (b.hb < a.hb ? b : a));
        reached.forEach((x) => x !== deepest && entered.add(String(x.p.id)));
        enter(deepest.p, nextHp);
      }
    }
    segs.forEach((sg, i) => (sg.end = i + 1 < segs.length ? segs[i + 1].start : durMs));
    const active = (a, pid) => !Array.isArray(a.ph) || a.ph.map(String).includes(String(pid));
    const rows = [];
    for (const a of enc.abilities || []) {
      if (!inDiff(a)) continue;
      const first = Number(rv(a.first)) || 0, every = Number(rv(a.every)) || 0;
      const burst = a.burst?.count > 1 ? { n: a.burst.count, every: a.burst.every_ms || 0 } : null;
      const casts = [];
      let next = null;
      segs.forEach((sg, si) => {
        const on = active(a, sg.id), wasOn = si > 0 && active(a, segs[si - 1].id);
        if (!on) { next = null; return; }
        if (!wasOn || (next === null && si === 0)) next = sg.start + first;
        while (next !== null && next < sg.end && casts.length < 400) {
          casts.push({ t: next, main: true });
          if (burst) for (let k = 1; k < burst.n; k++) { const bt = next + k * burst.every; if (bt < durMs) casts.push({ t: bt, main: false }); }
          if (!every) { next = Infinity; break; }
          next += every;
        }
      });
      rows.push({ a, casts });
    }
    // shield cycle (simplified): cast, broken after the chosen time, then the Moment of Opportunity / pause
    let cycle = null;
    if (enc.cycle) {
      const c = enc.cycle, bars = [];
      let t = c.first || 0, k = 0;
      while (t < durMs && bars.length < 60) {
        const hp = 100 - (t / durMs) * 100;
        const later = c.later ? (hp > c.later.above_pct ? c.later.above : c.later.below) : String(Math.min(k + 1, Object.keys(c.v).length));
        const v = c.v[k === 0 ? '1' : later] || c.v['1'];
        const cast = Number(rv(v?.cast)) || 30000;
        const len = Math.min(cast, intr * 1000);
        bars.push({ t, len, fail: intr * 1000 >= cast, v: k === 0 ? '1' : later });
        t += len + (Number(rv(c.repeat)) || 0) + (Number(rv(c.gap)) || 0) + (rv(c.repeat) ? 0 : 5000);
        k++;
      }
      cycle = bars;
    }
    const enrage = enc.enrage?.ms ?? null;
    return { segs, rows, cycle, enrage };
  }
  const sim = $derived(e ? simulate(e, dur * 1000) : null);
  const abil = $derived(e ? (e.abilities || []).filter(inDiff) : []);
  const phases = $derived(e ? (e.phases || []).filter(inDiff) : []);

  // ---- telegraph drawing (shapes as the client describes them; forward = up) ----
  function norm(t) {
    const map = { rect: 'rectangle', 'aura?': 'unknown', 6: 'unknown' };
    return { sh: map[t.sh] || t.sh, p: (t.p || []).map(Number), o: (t.o || [0, 0]).map(Number), r: Number(t.r || 0) };
  }
  function reach(t) {
    const [p0 = 0, p1 = 0, p2 = 0] = t.p;
    const r = { circle: p0, ring: p1, square: Math.hypot(p0, p2), rectangle: Math.hypot(p0, p2), cone: p1, cross: p2 / 2 + p0 }[t.sh] ?? p0;
    return r + Math.hypot(t.o[0], t.o[1]);
  }
  function sector(r0, r1, deg) {
    const a = Math.min(deg, 359.9) * Math.PI / 360;
    const pt = (r, g) => [r * Math.sin(g), -r * Math.cos(g)];
    const [x1, y1] = pt(r1, -a), [x2, y2] = pt(r1, a), large = deg > 180 ? 1 : 0;
    if (r0 <= 0) return `M0 0 L${x1} ${y1} A${r1} ${r1} 0 ${large} 1 ${x2} ${y2} Z`;
    const [x3, y3] = pt(r0, a), [x4, y4] = pt(r0, -a);
    return `M${x4} ${y4} L${x1} ${y1} A${r1} ${r1} 0 ${large} 1 ${x2} ${y2} L${x3} ${y3} A${r0} ${r0} 0 ${large} 0 ${x4} ${y4} Z`;
  }
  function teleView(list) {
    const ts = list.map(norm);
    const R = Math.ceil(Math.max(6, ...ts.map(reach)) / 5) * 5 + 2;
    return { ts, R, step: R > 60 ? 20 : R > 25 ? 10 : 5 };
  }
  const teleText = (t) => {
    const [p0 = 0, p1 = 0, p2 = 0] = t.p;
    const m = (v) => `${num(Math.round(v * 10) / 10)} m`;
    switch (t.sh) {
      case 'circle': return tx(`Kreis ${m(p0)}`, `circle ${m(p0)}`, `cercle ${m(p0)}`);
      case 'ring': return tx(`Ring ${m(p0)}–${m(p1)}`, `ring ${m(p0)}–${m(p1)}`, `anneau ${m(p0)}–${m(p1)}`);
      case 'cone': return p2 > 0 ? tx(`Kegel ${m(p1)}, ${num(p2)}°`, `cone ${m(p1)}, ${num(p2)}°`, `cône ${m(p1)}, ${num(p2)}°`) : tx(`Linie ${m(p1)}`, `line ${m(p1)}`, `ligne ${m(p1)}`);
      case 'square': return tx(`Rechteck ${m(2 * p0)} × ${m(2 * p2)}`, `rectangle ${m(2 * p0)} × ${m(2 * p2)}`, `rectangle ${m(2 * p0)} × ${m(2 * p2)}`);
      case 'rectangle': return tx(`Linie ${m(2 * p0)} × ${m(p2)}`, `line ${m(2 * p0)} × ${m(p2)}`, `ligne ${m(2 * p0)} × ${m(p2)}`);
      case 'cross': return tx('Kreuz', 'cross', 'croix');
      default: return tx('Fläche', 'area', 'zone');
    }
  };
  const teleSum = (ts) => {
    const c = new Map();
    for (const t of ts) { const k = teleText(t); c.set(k, (c.get(k) || 0) + 1); }
    return [...c].map(([k, n]) => (n > 1 ? `${n}× ${k}` : k)).join(', ');
  };
  const uniq = (refs) => refs.filter((r, i) => refs.findIndex((q) => nameOf(q) === nameOf(r)) === i);
  const COLORS = ['#ff6a4a', '#f6c234', '#6ec3e6', '#a48cff'];

  // timeline layout
  const W = 900, LBL = 170, ROW = 22, TOP = 26;
  const xOf = (ms) => LBL + (ms / (dur * 1000)) * (W - LBL - 10);
  const ticks = $derived.by(() => {
    const step = dur <= 120 ? 15 : dur <= 300 ? 30 : 60;
    const out = [];
    for (let s = 0; s <= dur; s += step) out.push(s);
    return out;
  });
  const PH_COLORS = ['#2a2826', '#33302b', '#2a2826', '#33302b', '#2a2826', '#33302b'];
</script>

{#if e}
  <section class="card bzf">
    <h2>
      {tx('Bezgelor-Kampfübersicht', 'Bezgelor fight overview', 'Aperçu du combat Bezgelor')}
      <span class="badge" title={tx('So läuft der Kampf auf dem Bezgelor-Privatserver. Das Original-WildStar kann anders gewesen sein.', 'How the fight runs on the Bezgelor private server. The original WildStar may have differed.', 'Le combat tel que le serveur privé Bezgelor le joue. L’original a pu être différent.')}>{tx('Bezgelor-Server · nicht Original', 'Bezgelor server · not the original', 'Serveur Bezgelor · pas l’original')}</span>
    </h2>
    <p class="lead">
      {#if ROUTE[f.inst.kind]}<a href="#/{ROUTE[f.inst.kind]}/{f.inst.slug}">{f.inst.n}</a>{:else}{f.inst.n}{/if}{#if e.role}{' · '}{tx(...(ROLE[e.role] || [e.role, e.role, e.role]))}{/if}.
      {tx('So hat der Bezgelor-Server diesen Kampf nachgebaut: Phasen, Zeitplan der Fähigkeiten und Werte stammen aus seinen Kampfskripten, nicht aus dem Original-Spiel.',
        'How the Bezgelor server rebuilt this fight: phases, ability timings and values come from its encounter scripts, not from the original game.',
        'Comment le serveur Bezgelor a recréé ce combat : phases, minutage et valeurs viennent de ses scripts, pas du jeu original.')}
    </p>

    {#if fights.length > 1}
      <div class="seg wrapseg">
        {#each fights as x, i}<button class:on={i === pick} onclick={() => (pick = i)}>{x.inst.n}</button>{/each}
      </div>
    {/if}

    <div class="ctl">
      {#if hasVet}
        <div class="seg" role="group" aria-label={tx('Schwierigkeit', 'Difficulty', 'Difficulté')}>
          <button class:on={diff === 'normal'} onclick={() => (diff = 'normal')}>{tx('Normal', 'Normal', 'Normal')}</button>
          <button class:on={diff === 'veteran'} onclick={() => (diff = 'veteran')}>{tx('Veteran', 'Veteran', 'Vétéran')}</button>
        </div>
      {/if}
    </div>

    <ul class="facts">
      {#if rv(e.hp)}<li><b>{num(rv(e.hp))}</b><span>{tx('Leben', 'health', 'santé')}{#if rv(e.lvl)}{' · '}{tx('Stufe', 'level', 'niveau')} {rv(e.lvl)}{/if}</span></li>{:else if rv(e.lvl)}<li><b>{rv(e.lvl)}</b><span>{tx('Stufe', 'level', 'niveau')}</span></li>{/if}
      <li><b>× {num(e.dmg?.[diff] ?? 1)}</b><span>{tx('Schadensfaktor des Servers', 'server damage scale', 'facteur de dégâts')}</span></li>
      {#if e.enrage?.ms}<li><b>{sec(e.enrage.ms)}</b><span>{tx('Wutanfall (Enrage)', 'enrage', 'enrage')}</span></li>{/if}
      {#if e.interrupt_armor != null}<li><b>{e.interrupt_armor < 0 ? '∞' : e.interrupt_armor}</b><span>{e.interrupt_armor < 0 ? tx('nicht unterbrechbar', 'cannot be interrupted', 'non interruptible') : tx('Unterbrechungsrüstung', 'interrupt armor', 'armure d’interruption')}</span></li>{/if}
      {#if phases.length > 1}<li><b>{phases.length}</b><span>{tx('Phasen', 'phases', 'phases')}</span></li>{/if}
      {#if e.leash_range}<li><b>{num(e.leash_range)} m</b><span>{tx('Leine (Rückzug)', 'leash range', 'laisse')}</span></li>{/if}
    </ul>
    {#if e.aa || e.passives}
      <p class="small">
        {#if Array.isArray(rv(e.aa)) && rv(e.aa).length}{tx('Standardangriff', 'Auto-attack', 'Attaque automatique')}: {#each uniq(rv(e.aa)) as r, i}{#if i}{', '}{/if}{#if r.id}<a href="#/spells/{r.id}">{nameOf(r)}</a>{:else}{nameOf(r)}{/if}{/each}.{/if}
        {#if e.stationary} {tx('Bewegt sich nicht von der Stelle.', 'Does not move.', 'Ne bouge pas.')}{/if}
        {#if e.passives?.length} {tx('Dauerhaft', 'Passive', 'Passif')}: {#each uniq(e.passives) as r, i}{#if i}{', '}{/if}{#if r.id}<a href="#/spells/{r.id}">{nameOf(r)}</a>{:else}{nameOf(r)}{/if}{/each}.{/if}
      </p>
    {/if}

    {#if e.mod}
      <div class="note mod">
        <b>{tx('Eigene Sondermechanik', 'Own special mechanics', 'Mécaniques spéciales')}</b>
        {tx('Für diesen Kampf hat Bezgelor zusätzlich eigenen Servercode geschrieben (z. B. Zusatzgegner, Bodeneffekte, Sonderphasen). Das lässt sich nicht automatisch aus den Daten lesen; Zeitleiste und Liste zeigen nur den datengetriebenen Teil.',
          'Bezgelor also wrote its own server code for this fight (adds, ground effects, special stages …). That cannot be read from the data automatically; the timeline and list show only the data-driven part.',
          'Bezgelor a aussi écrit du code serveur propre pour ce combat (renforts, effets au sol, phases spéciales …). Il n’est pas lisible automatiquement ; la chronologie et la liste ne montrent que la partie pilotée par les données.')}
        {#if e.notes}<span class="en"><span class="muted">{tx('Notiz der Bezgelor-Entwickler (englisch):', 'Bezgelor developers’ note:', 'Note des développeurs (anglais) :')}</span> {e.notes}</span>{/if}
      </div>
    {:else if e.notes}
      <p class="small"><span class="muted">{tx('Notiz der Bezgelor-Entwickler (englisch):', 'Bezgelor developers’ note:', 'Note des développeurs (anglais) :')}</span> {e.notes}</p>
    {/if}

    {#if e.cycle}
      {@const c = e.cycle}
      <h3>{tx('Schild-Zyklus', 'Shield cycle', 'Cycle du bouclier')}</h3>
      <p class="small">
        {tx(`Der Boss wird unverwundbar und wirkt einen langen Zauber. Er hat ${c.armor} Punkte Unterbrechungsrüstung: erst die ${c.armor + 1}. Unterbrechung stoppt den Zauber.`,
          `The boss turns invulnerable and casts a long spell. He has ${c.armor} points of interrupt armor: only interrupt ${c.armor + 1} stops the cast.`,
          `Le boss devient invulnérable et lance un long sort. Il a ${c.armor} points d’armure d’interruption : seule la ${c.armor + 1}e interruption l’arrête.`)}
        {#if e.moo} {tx('Danach folgt', 'Then comes', 'Suit')} {#if e.moo.id}<a href="#/spells/{e.moo.id}">{nameOf(e.moo)}</a>{:else}{nameOf(e.moo)}{/if}{#if rv(c.repeat)}{' ('}{sec(rv(c.repeat))}){/if}{tx(' – der Boss nimmt erhöhten Schaden.', ' – the boss takes extra damage.', ' – le boss subit plus de dégâts.')}{/if}
        {#if c.fail?.length} {tx('Läuft der Zauber durch, erleiden alle', 'If the cast completes, everyone takes', 'Si le sort aboutit, tous subissent')} {c.fail.map((x) => num(Math.round(x * 100)) + ' %').join(' → ')} {tx('ihrer maximalen Lebenspunkte als Schaden.', 'of their maximum health as damage.', 'de leur santé max. en dégâts.')}{/if}
      </p>
      <div class="scroll">
        <table class="list">
          <thead><tr><th>{tx('Variante', 'Variant', 'Variante')}</th><th>{tx('Zauber', 'Spell', 'Sort')}</th><th class="r">{tx('Wirkzeit', 'Cast', 'Incantation')}</th><th>{tx('Zusatz', 'Extra', 'En plus')}</th></tr></thead>
          <tbody>
            {#each Object.entries(c.v) as [k, v]}
              {@const s = rv(v.s)}
              <tr>
                <td>{k}{#if c.later && k !== '1'}{' '}<span class="muted">({k === c.later.above ? tx(`über ${c.later.above_pct} % Leben`, `above ${c.later.above_pct} % health`, `au-dessus de ${c.later.above_pct} %`) : tx(`unter ${c.later.above_pct} % Leben`, `below ${c.later.above_pct} % health`, `sous ${c.later.above_pct} %`)})</span>{/if}</td>
                <td>{#if s?.id}<a href="#/spells/{s.id}">{nameOf(s)}</a>{:else}{nameOf(s)}{/if}</td>
                <td class="r">{sec(rv(v.cast))}</td>
                <td>
                  {[v.push && tx('stößt die Gruppe zurück', 'knocks the group back', 'repousse le groupe'), v.hold === 'anchor' && tx('fesselt an einen Anker', 'tethers to an anchor', 'attache à une ancre'), v.hold === 'weapon' && tx('entwaffnet', 'disarms', 'désarme')].filter(Boolean).join(', ')}
                  {#if v.aura}{' ('}{#if v.aura.id}<a href="#/spells/{v.aura.id}">{nameOf(v.aura)}</a>{:else}{nameOf(v.aura)}{/if}){/if}
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    {/if}

    {#if phases.length}
      <h3>{tx('Phasen', 'Phases', 'Phases')}</h3>
      <div class="phases">
        {#each phases as p}
          <div class="ph">
            <b>{phaseName(p.id)}</b>
            <span class="hp">{!(rv(p.hb) > 0) ? tx('nur durch Zeitgeber oder Ereignis', 'only by a timer or event', 'seulement par minuterie ou événement') : rv(p.hb) >= 100 ? tx('ab Kampfbeginn', 'from the pull', 'dès le début') : tx(`unter ${rv(p.hb)} % Leben`, `below ${rv(p.hb)} % health`, `sous ${rv(p.hb)} % de santé`)}</span>
            {#if p.after}<small>{tx(`nach ${sec(p.after.ms)} weiter zu`, `after ${sec(p.after.ms)} on to`, `après ${sec(p.after.ms)} vers`)} {phaseName(p.after.to)}</small>{/if}
            {#each acts(p.enter) as x}<small>{x.pre}{#if x.ref}{#if x.ref.id}<a href="#/{x.ref.t}/{x.ref.id}">{nameOf(x.ref) || tx('Einheit', 'unit', 'unité')}</a>{:else}{nameOf(x.ref) || tx('Helfer', 'helpers', 'aides')}{/if}{/if}{x.post || ''}</small>{/each}
            {#if abil.some((a) => !a.ph || a.ph.map(String).includes(String(p.id)))}
              <small class="muted">{abil.filter((a) => !a.ph || a.ph.map(String).includes(String(p.id))).map((a) => nameOf(rv(a.s)) || a.n).filter((v, i, l) => l.indexOf(v) === i).join(', ')}</small>
            {/if}
          </div>
        {/each}
      </div>
    {/if}

    {#if sim && (sim.rows.length || sim.cycle)}
      <h3>{tx('Zeitleiste', 'Timeline', 'Chronologie')}</h3>
      <div class="ctl">
        <label>{tx('Kampfdauer', 'Fight length', 'Durée du combat')} <output>{clock(dur)}</output>
          <input type="range" min="30" max="600" step="10" bind:value={dur} /></label>
        {#if e.cycle}<label>{tx('Unterbrechung gelingt nach', 'Interrupt lands after', 'Interruption après')} <output>{intr} s</output>
          <input type="range" min="1" max={Math.round((Number(rv(e.cycle.v['1']?.cast)) || 30000) / 1000) + 2} step="1" bind:value={intr} /></label>{/if}
      </div>
      <div class="scroll">
        <svg viewBox="0 0 {W} {TOP + (sim.rows.length + (sim.cycle ? 1 : 0)) * ROW + 8}" class="tl" role="img" aria-label={tx('Zeitleiste der Fähigkeiten', 'Ability timeline', 'Chronologie des capacités')}>
          {#each sim.segs as sg, i}
            <rect x={xOf(sg.start)} y="0" width={Math.max(0, xOf(sg.end) - xOf(sg.start))} height={TOP + (sim.rows.length + (sim.cycle ? 1 : 0)) * ROW} fill={PH_COLORS[i % PH_COLORS.length]} />
            <text x={xOf(sg.start) + 4} y="12" class="ph">{phaseName(sg.id)}</text>
          {/each}
          {#each ticks as s}
            <line x1={xOf(s * 1000)} x2={xOf(s * 1000)} y1="16" y2={TOP + (sim.rows.length + (sim.cycle ? 1 : 0)) * ROW} class="grid" />
            <text x={xOf(s * 1000)} y="24" class="tick" text-anchor="middle">{clock(s)}</text>
          {/each}
          {#if sim.cycle}
            <text x="4" y={TOP + ROW * 0.7} class="lbl">{tx('Schild-Zyklus', 'Shield cycle', 'Cycle du bouclier')}</text>
            {#each sim.cycle as b}
              <rect x={xOf(b.t)} y={TOP + 4} width={Math.max(2, xOf(b.t + b.len) - xOf(b.t))} height={ROW - 8} class={b.fail ? 'fail' : 'cyc'}><title>{tx('Variante', 'Variant', 'Variante')} {b.v} · {clock(b.t / 1000)}{b.fail ? ' · ' + tx('nicht unterbrochen', 'not interrupted', 'non interrompu') : ''}</title></rect>
            {/each}
          {/if}
          {#each sim.rows as r, i}
            {@const y = TOP + (i + (sim.cycle ? 1 : 0)) * ROW}
            <text x="4" y={y + ROW * 0.7} class="lbl">{(nameOf(rv(r.a.s)) || r.a.n || '').slice(0, 24)}</text>
            {#each r.casts as c}
              {#if r.a.jit && c.main}<rect x={xOf(c.t - r.a.jit)} y={y + ROW / 2 - 1} width={Math.max(0, xOf(c.t + r.a.jit) - xOf(c.t - r.a.jit))} height="2" class="jit" />{/if}
              <rect x={xOf(c.t) - (c.main ? 3 : 1.5)} y={y + (c.main ? 5 : 8)} width={c.main ? 6 : 3} height={c.main ? ROW - 10 : ROW - 16} rx="1" class={r.a.tel ? 'cast tel' : 'cast'}><title>{nameOf(rv(r.a.s)) || r.a.n} · {clock(c.t / 1000)}</title></rect>
            {/each}
          {/each}
          {#if sim.enrage && sim.enrage <= dur * 1000}
            <line x1={xOf(sim.enrage)} x2={xOf(sim.enrage)} y1="0" y2={TOP + (sim.rows.length + (sim.cycle ? 1 : 0)) * ROW} class="enr" />
            <text x={xOf(sim.enrage) - 4} y="12" class="enrt" text-anchor="end">{tx('Wutanfall', 'Enrage', 'Enrage')}</text>
          {/if}
        </svg>
      </div>
      <p class="small muted">{tx('Vereinfacht: die Lebenspunkte fallen gleichmäßig über die gewählte Kampfdauer, daraus ergeben sich die Phasenwechsel. Der dünne Strich zeigt die zufällige Streuung des Zeitpunkts. Gelb = Fähigkeit mit Telegraf.',
        'Simplified: health falls evenly over the chosen fight length, which sets the phase changes. The thin line shows the random spread of each cast. Yellow = ability with a telegraph.',
        'Simplifié : la santé baisse régulièrement sur la durée choisie, ce qui fixe les changements de phase. Le trait fin montre la dispersion aléatoire. Jaune = capacité avec télégraphe.')}</p>
    {/if}

    {#if abil.length}
      <h3>{tx('Fähigkeiten', 'Abilities', 'Capacités')} <span class="n">{abil.length}</span></h3>
      <div class="scroll">
        <table class="list ab">
          <thead><tr>
            <th>{tx('Fähigkeit', 'Ability', 'Capacité')}</th><th>{tx('Wann', 'When', 'Quand')}</th><th>{tx('Ziel', 'Target', 'Cible')}</th>
            <th>{tx('Telegraf', 'Telegraph', 'Télégraphe')}</th><th>{tx('Quelle', 'Source', 'Source')}</th>
          </tr></thead>
          <tbody>
            {#each abil as a}
              {@const s = rv(a.s)}
              <tr>
                <td>
                  {#if s?.id}<a href="#/spells/{s.id}">{nameOf(s) || a.n}</a>{:else}{nameOf(s) || a.n}{/if}
                  {#if a.vs && diff === 'veteran'}{' '}<span class="muted">→</span> {#if a.vs.id}<a href="#/spells/{a.vs.id}">{nameOf(a.vs)}</a>{:else}{nameOf(a.vs)}{/if}{/if}
                  {#if a.diff}<span class="tag">{a.diff === 'veteran' ? 'V' : 'N'}</span>{/if}
                  {#if a.cast}<small>{tx('Wirkzeit', 'cast', 'incantation')} {sec(a.cast)}{#if a.chan}{' · '}{tx('kanalisiert', 'channel', 'canalisé')} {sec(a.chan)}{/if}{#if a.range}{' · '}{num(a.range)} m{/if}</small>{/if}
                  {#if a.hz}<small>{tx('hinterlässt eine Bodenfläche', 'leaves a ground effect', 'laisse une zone au sol')}{#if a.hz.u?.id}{' ('}<a href="#/creatures/{a.hz.u.id}">{nameOf(a.hz.u)}</a>){/if}{#if a.hz.ms}, {sec(a.hz.ms)}{/if}</small>{/if}
                  {#each acts(a.act) as x}<small>{x.pre}{#if x.ref}{#if x.ref.id}<a href="#/{x.ref.t}/{x.ref.id}">{nameOf(x.ref) || tx('Einheit', 'unit', 'unité')}</a>{:else}{nameOf(x.ref) || tx('Helfer', 'helpers', 'aides')}{/if}{/if}{x.post || ''}</small>{/each}
                </td>
                <td class="when">
                  {#if rv(a.every)}{tx('alle', 'every', 'toutes les')} {sec(rv(a.every))}{#if a.jit}{' '}<span class="muted">± {sec(a.jit)}</span>{/if}<small>{tx('erstmals nach', 'first after', 'd’abord après')} {sec(rv(a.first) || 0)}</small>{:else}{tx('einmal nach', 'once after', 'une fois après')} {sec(rv(a.first) || 0)}{/if}
                  {#if a.burst?.count > 1}<small>{a.burst.count}× {tx('im Abstand von', 'every', 'toutes les')} {sec(a.burst.every_ms)}</small>{/if}
                  {#if a.ph}<small>{a.ph.map(phaseName).join(', ')}</small>{/if}
                </td>
                <td>{tgt(a.tgt)}</td>
                <td class="tcell">
                  {#if a.tel}
                    {@const v = teleView(a.tel)}
                    <svg viewBox="{-v.R} {-v.R} {2 * v.R} {2 * v.R}" class="tele" role="img" aria-label={teleSum(v.ts)}>
                      {#each Array.from({ length: Math.floor((v.R - 0.01) / v.step) }, (_, i) => (i + 1) * v.step) as rr}<circle r={rr} class="ring" stroke-width={v.R / 90} />{/each}
                      {#each v.ts as t, i}
                        {@const [p0 = 0, p1 = 0, p2 = 0, , p4 = 0] = t.p}
                        {@const c = COLORS[i % COLORS.length]}
                        <g transform="translate({t.o[0]} {-t.o[1]}) rotate({t.r})" fill={c} fill-opacity=".3" stroke={c} stroke-width={v.R / 70}>
                          {#if t.sh === 'circle'}<circle r={p0} />
                          {:else if t.sh === 'ring'}<path fill-rule="evenodd" d="M{-p1} 0 A{p1} {p1} 0 1 0 {p1} 0 A{p1} {p1} 0 1 0 {-p1} 0 Z M{-p0} 0 A{p0} {p0} 0 1 1 {p0} 0 A{p0} {p0} 0 1 1 {-p0} 0 Z" />
                          {:else if t.sh === 'square'}<rect x={-p0} y={-p2} width={2 * p0} height={2 * p2} />
                          {:else if t.sh === 'rectangle'}<rect x={-p0} y={-p2} width={2 * p0} height={p2} />
                          {:else if t.sh === 'cone'}{#if p2 > 0}<path d={sector(p0, p1, p2)} />{:else}<rect x={-(p4 || 1) / 2} y={-p1} width={p4 || 1} height={p1} />{/if}
                          {:else if t.sh === 'cross'}<rect x={-p0 / 2} y={-p2 / 2} width={p0} height={p2} /><rect x={-p2 / 2} y={-p0 / 2} width={p2} height={p0} />
                          {:else}<circle r={p0 || 2} fill-opacity=".1" stroke-dasharray="1 1" />{/if}
                        </g>
                      {/each}
                      <path d="M0 {-v.R / 18} L{v.R / 28} {v.R / 28} L0 {v.R / 60} L{-v.R / 28} {v.R / 28} Z" fill="#fff" />
                    </svg>
                    <small>{teleSum(v.ts)}</small>
                  {/if}
                </td>
                <td>{#if a.prov && PROV[a.prov]}<span class="prov {a.prov}" title={tx(PROV[a.prov][3], PROV[a.prov][4], PROV[a.prov][5])}>{tx(PROV[a.prov][0], PROV[a.prov][1], PROV[a.prov][2])}</span>{/if}</td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    {/if}
    {#if e.enrage?.ms}
      <p class="small">{tx('Wutanfall nach', 'Enrage after', 'Enrage après')} {sec(e.enrage.ms)}: {acts(e.enrage.act).map((x) => x.pre).join(', ') || tx('der Boss wird stärker', 'the boss grows stronger', 'le boss devient plus fort')}.</p>
    {/if}
    <p class="small muted">{tx('Quelle: Kampfskripte des Bezgelor-Servers. Spieldaten = aus dem Client abgeleitet, belegt = aus Guides/Videos/Patchnotes, geschätzt = von den Entwicklern angenommen. Der Server kann sich mit jeder Version ändern.',
      'Source: the Bezgelor server’s encounter scripts. Game data = derived from the client, sourced = from guides/videos/patch notes, estimated = assumed by the developers. The server may change with every release.',
      'Source : scripts de combat du serveur Bezgelor. Données du jeu = tirées du client, sourcé = guides/vidéos/notes, estimé = supposé par les développeurs. Le serveur peut changer à chaque version.')}</p>
  </section>
{/if}

<style>
  .bzf { min-width: 0; max-width: 100%; overflow: hidden; }
  .bzf h2 { font-size: 1.2rem; color: var(--text); margin: 0 0 .45rem; padding-bottom: .3rem; border-bottom: 1px solid var(--line); display: flex; flex-wrap: wrap; align-items: center; gap: .3rem .7rem; }
  .badge { font: 600 .72rem/1 system-ui, sans-serif; letter-spacing: .02em; text-transform: uppercase; color: #1a1406; background: var(--brand); padding: .3rem .45rem; border-radius: var(--r); cursor: help; }
  h3 { font-size: 1rem; margin: 1.1rem 0 .4rem; color: var(--text-2); }
  h3 .n, .n { font-family: system-ui, sans-serif; color: var(--muted); font-size: .8rem; font-weight: 400; margin-left: .3rem; }
  .lead { margin: 0 0 .6rem; color: var(--text-2); max-width: 85ch; }
  .small { font-size: .85rem; color: var(--text-2); margin: .4rem 0; max-width: 95ch; line-height: 1.5; }
  .muted { color: var(--muted); }
  .ctl { display: flex; flex-wrap: wrap; gap: .6rem 1.6rem; align-items: end; margin: .4rem 0 .6rem; }
  .ctl label { display: grid; gap: .15rem; font-size: .82rem; color: var(--muted); }
  .ctl output { color: var(--text); font-weight: 600; }
  input[type=range] { width: 220px; padding: 0; accent-color: var(--brand); }
  .seg { display: inline-flex; border: 1px solid var(--line); border-radius: var(--r); overflow: hidden; }
  .wrapseg { flex-wrap: wrap; margin: 0 0 .5rem; }
  .seg button { font: 600 .85rem system-ui, sans-serif; background: none; color: var(--text-2); border: 0; padding: .45rem .8rem; cursor: pointer; }
  .seg button.on { background: var(--brand); color: #1a1406; }
  .facts { display: flex; flex-wrap: wrap; gap: .4rem 1.8rem; margin: .4rem 0; padding: 0; list-style: none; }
  .facts b { display: block; font: 600 1.15rem var(--head); color: var(--text); }
  .facts span { color: var(--muted); font-size: .78rem; }
  .note.mod { border-left: 3px solid var(--warm); background: var(--surface-1); padding: .55rem .8rem; margin: .7rem 0; font-size: .85rem; color: var(--text-2); line-height: 1.5; }
  .note.mod b { color: var(--warm); margin-right: .3rem; }
  .note .en { display: block; margin-top: .35rem; }
  .phases { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); border: 1px solid var(--line); }
  .ph { padding: .5rem .7rem; border-right: 1px solid var(--line); border-bottom: 1px solid var(--line-soft); background: var(--surface-1); }
  .ph b { display: block; font-family: var(--head); }
  .ph .hp { display: block; color: var(--brand); font-size: .8rem; font-weight: 600; }
  .ph small, td small { display: block; font-size: .78rem; color: var(--text-2); margin-top: .15rem; }
  .ph small.muted { color: var(--muted); }
  .scroll { overflow-x: auto; }
  svg.tl { width: 100%; min-width: 640px; height: auto; display: block; font-family: system-ui, sans-serif; }
  .tl .ph { font-size: 10px; fill: var(--muted); }
  .tl .tick { font-size: 9px; fill: var(--muted); }
  .tl .grid { stroke: #3a3732; stroke-width: .5; }
  .tl .lbl { font-size: 11px; fill: var(--text-2); }
  .tl .cast { fill: var(--accent); }
  .tl .cast.tel { fill: var(--brand); }
  .tl .jit { fill: var(--accent); opacity: .35; }
  .tl .cyc { fill: var(--violet); }
  .tl .fail { fill: var(--dom); }
  .tl .enr { stroke: var(--dom); stroke-width: 1.5; stroke-dasharray: 4 3; }
  .tl .enrt { font-size: 10px; fill: var(--dom); }
  table.list { width: 100%; border-collapse: collapse; }
  table.list th { text-align: left; font-size: .75rem; color: var(--muted); font-weight: 600; padding: .3rem .4rem; border-bottom: 1px solid var(--line); }
  table.list td { padding: .4rem; font-size: .88rem; border-bottom: 1px solid var(--line-soft); vertical-align: top; }
  .r { text-align: right; white-space: nowrap; }
  .when { white-space: nowrap; }
  .tcell { width: 130px; }
  svg.tele { width: 84px; height: 84px; display: block; background: var(--surface-1); }
  .tele .ring { fill: none; stroke: #3a3732; }
  .tag { margin-left: .35rem; padding: 0 .25rem; border: 1px solid var(--line); font-size: .7rem; color: var(--text-2); }
  .prov { font-size: .72rem; padding: .1rem .35rem; border: 1px solid var(--line); white-space: nowrap; cursor: help; }
  .prov.derived { color: #7fd47f; border-color: #3c5a3c; }
  .prov.reference { color: var(--accent); border-color: #2f5566; }
  .prov.guess { color: var(--muted); }
  @media (max-width: 640px) { .tcell { width: 96px; } svg.tele { width: 72px; height: 72px; } }
</style>
