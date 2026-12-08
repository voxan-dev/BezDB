<script>
  import { D } from '../lib/base.js';
  import { tx } from '../lib/i18n.js';
  // Spawn points. Game coordinates: x east, z south (world units).
  // With a zone map ([folder, west, north, east, south]) the points sit on the game's map:
  // the texture is a square around the middle of the zone bounds, side = the longer edge.
  import { app } from '../lib/state.svelte.js';
  let { points, map = null } = $props();

  let mapOk = $state(true);
  let big = $state(false);
  let view = $state(null); // {x, z, s}: top-left corner and side of the visible square
  let svg = $state();
  let drag = null;

  const sq = $derived.by(() => {
    if (!map || !mapOk) return null;
    const [, w, n, e, s] = map;
    const side = Math.max(e - w, s - n);
    return { x: (w + e) / 2 - side / 2, z: (n + s) / 2 - side / 2, s: side, w, n, e, so: s };
  });
  const pts = $derived(sq ? points.filter((p) => p[0] >= sq.w - 50 && p[0] <= sq.e + 50 && p[1] >= sq.n - 50 && p[1] <= sq.so + 50) : points);
  const fit = $derived.by(() => {
    const xs = pts.map((p) => p[0]), zs = pts.map((p) => p[1]);
    const minX = Math.min(...xs), maxX = Math.max(...xs), minZ = Math.min(...zs), maxZ = Math.max(...zs);
    let s = Math.max(maxX - minX, maxZ - minZ, 60) * 1.35;
    if (sq) s = Math.min(Math.max(s, sq.s * (big ? 0.35 : 0.22)), sq.s);
    return { x: (minX + maxX) / 2 - s / 2, z: (minZ + maxZ) / 2 - s / 2, s };
  });
  const whole = $derived(sq ? { x: sq.x, z: sq.z, s: sq.s } : fit);
  const v = $derived(view ?? fit);
  const r = $derived(v.s * (big ? 0.006 : 0.011));

  $effect(() => { points; map; view = null; mapOk = true; });

  function zoom(f, cx = v.x + v.s / 2, cz = v.z + v.s / 2) {
    const max = sq ? sq.s * 1.1 : fit.s * 4;
    const s = Math.min(Math.max(v.s * f, 40), max);
    view = { x: cx - (cx - v.x) * (s / v.s), z: cz - (cz - v.z) * (s / v.s), s };
  }
  function toWorld(ev) {
    const b = svg.getBoundingClientRect();
    return [v.x + ((ev.clientX - b.left) / b.width) * v.s, v.z + ((ev.clientY - b.top) / b.height) * v.s];
  }
  function wheel(ev) {
    ev.preventDefault();
    const [cx, cz] = toWorld(ev);
    zoom(ev.deltaY > 0 ? 1.2 : 1 / 1.2, cx, cz);
  }
  function down(ev) {
    drag = { x: ev.clientX, y: ev.clientY, v: { ...v } };
    svg.setPointerCapture(ev.pointerId);
  }
  function move(ev) {
    if (!drag) return;
    const b = svg.getBoundingClientRect();
    view = { x: drag.v.x - ((ev.clientX - drag.x) / b.width) * drag.v.s, z: drag.v.z - ((ev.clientY - drag.y) / b.height) * drag.v.s, s: drag.v.s };
  }
  const up = () => (drag = null);
  const de = $derived(app.lang === 'de');
  const off = $derived(points.length - pts.length);
</script>

{#snippet plot()}
  <div class="wrap">
    <svg bind:this={svg} viewBox="{v.x} {v.z} {v.s} {v.s}" class="plot" class:map={sq} role="img" aria-label="Spawn points"
         onwheel={wheel} onpointerdown={down} onpointermove={move} onpointerup={up} onpointercancel={up}>
      {#if sq}
        <rect x={sq.x - sq.s} y={sq.z - sq.s} width={sq.s * 3} height={sq.s * 3} fill="#000" />
        <image href="{D}maps/{map[0]}.webp" x={sq.x} y={sq.z} width={sq.s} height={sq.s} onerror={() => (mapOk = false)} />
      {:else}
        <defs><pattern id="g" x="0" y="0" width={v.s / 10} height={v.s / 10} patternUnits="userSpaceOnUse"><path d="M{v.s / 10} 0H0V{v.s / 10}" fill="none" stroke="var(--line)" stroke-width={v.s / 300} /></pattern></defs>
        <rect x={v.x} y={v.z} width={v.s} height={v.s} fill="url(#g)" />
      {/if}
      {#each pts as p}<circle cx={p[0]} cy={p[1]} {r} stroke-width={r * 0.35} />{/each}
    </svg>
    <div class="tools">
      <button onclick={() => zoom(1 / 1.5)} title={tx('Hineinzoomen', 'Zoom in', 'Zoom avant')}>+</button>
      <button onclick={() => zoom(1.5)} title={tx('Herauszoomen', 'Zoom out', 'Zoom arrière')}>−</button>
      {#if sq}<button onclick={() => (view = whole)} title={tx('Ganze Karte', 'Whole map', 'Carte entière')}>⤢</button>{/if}
      <button onclick={() => (view = null)} title={tx('Auf Fundorte', 'Fit points', 'Centrer sur les points')}>◎</button>
      <button onclick={() => { big = !big; view = null; }} title={big ? (tx('Schließen', 'Close', 'Fermer')) : (tx('Groß anzeigen', 'Enlarge', 'Agrandir'))}>{big ? '✕' : '⛶'}</button>
    </div>
  </div>
  <p class="cap">
    {pts.length} {tx('Punkte', 'points', 'points')}{#if off > 0} · {off} {tx('außerhalb der Karte', 'outside the map', 'hors de la carte')}{/if}
    · x {Math.round(v.x + v.s / 2)}, z {Math.round(v.z + v.s / 2)}
  </p>
{/snippet}

{#if big}
  <div class="overlay" onclick={(e) => e.target === e.currentTarget && (big = false)} role="presentation">
    <div class="box">{@render plot()}</div>
  </div>
{:else}
  {@render plot()}
{/if}

<svelte:window onkeydown={(e) => big && e.key === 'Escape' && (big = false)} />

<style>
  .wrap { position: relative; }
  .plot { display: block; width: 100%; aspect-ratio: 1; background: var(--surface-2); border-radius: var(--r); touch-action: none; cursor: grab; user-select: none; }
  .plot:active { cursor: grabbing; }
  .plot.map { background: #000; }
  circle { fill: var(--accent); fill-opacity: .85; stroke: #06100f; }
  .tools { position: absolute; top: .5rem; right: .5rem; display: flex; flex-direction: column; gap: .3rem; }
  .tools button {
    width: 1.9rem; height: 1.9rem; border-radius: 3px; border: 1px solid var(--line); background: color-mix(in srgb, var(--bg) 80%, transparent);
    color: var(--text); font-size: .95rem; line-height: 1; cursor: pointer; backdrop-filter: blur(6px);
  }
  .tools button:hover { border-color: var(--accent); color: var(--accent); }
  .cap { margin: .5rem 0 0; font-size: .78rem; color: var(--muted); font-variant-numeric: tabular-nums; }
  .overlay { position: fixed; inset: 0; z-index: 100; background: rgba(0, 0, 0, .72); display: grid; place-items: center; padding: 2vh; }
  .box { width: min(92vh, 94vw); background: var(--surface); border: 1px solid var(--line); border-radius: var(--r); padding: .8rem; }
</style>
