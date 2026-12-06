<script>
  // Spawn points as a scatter plot. Game coordinates: x east, z south.
  let { points } = $props();
  const box = $derived.by(() => {
    const xs = points.map((p) => p[0]), zs = points.map((p) => p[1]);
    const minX = Math.min(...xs), maxX = Math.max(...xs), minZ = Math.min(...zs), maxZ = Math.max(...zs);
    const span = Math.max(maxX - minX, maxZ - minZ, 60) * 1.15;
    return { cx: (minX + maxX) / 2, cz: (minZ + maxZ) / 2, span };
  });
  const px = (p) => [50 + ((p[0] - box.cx) / box.span) * 100, 50 + ((p[1] - box.cz) / box.span) * 100];
</script>

<svg viewBox="0 0 100 100" class="plot" role="img" aria-label="Spawn points">
  <defs><pattern id="g" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M10 0H0V10" fill="none" stroke="var(--line)" stroke-width=".3" /></pattern></defs>
  <rect width="100" height="100" fill="url(#g)" />
  {#each points as p}{@const [x, y] = px(p)}<circle cx={x} cy={y} r="1.6" />{/each}
</svg>
<p class="cap">{points.length} · x {Math.round(box.cx)}, z {Math.round(box.cz)}</p>

<style>
  .plot { width: 100%; aspect-ratio: 1; background: var(--surface-2); border-radius: 10px; }
  circle { fill: var(--accent); fill-opacity: .75; stroke: var(--bg); stroke-width: .3; }
  .cap { margin: .5rem 0 0; font-size: .78rem; color: var(--muted); font-variant-numeric: tabular-nums; }
</style>
