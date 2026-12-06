<script>
  // Live 3D preview of a character: the race's body model plus the models of the chosen
  // options, all textured with one skin atlas put together from the options' region textures.
  // Data from pipeline/build_models.py (models/*.json, geo/*.bin, tex/*.tex).
  import { onMount } from 'svelte';
  import * as THREE from 'three';
  import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
  import { decodeTex } from '../lib/wstex.js';
  import { app } from '../lib/state.svelte.js';

  let { race, gender, labels } = $props();
  const de = $derived(app.lang === 'de');

  let host = $state();
  let status = $state('');
  let missing = $state(false);
  let renderer, scene, camera, controls, root, atlasCanvas, atlasTex, material;
  let doc = null, docKey = '';
  const geoCache = new Map(), texCache = new Map();
  let index = null;
  let bodyBox = null, headBox = null;
  let token = 0;

  const SLOT_ORDER = [24, 25, 26, 27, 28, 39];
  const HAT_HAIR = new Set([124, 125, 126]);

  async function getIndex() {
    if (!index) index = fetch('models/index.json').then((r) => (r.ok ? r.json() : [])).catch(() => []);
    return index;
  }
  async function getDoc(r, g) {
    const key = `${r}-${g}`;
    if (key === docKey && doc) return doc;
    const entry = (await getIndex()).find((e) => e.race === r && e.sex === g);
    if (!entry) return null;
    const d = await (await fetch(`models/${entry.file}.json`)).json();
    doc = d; docKey = key;
    return d;
  }
  function getGeo(meta) {
    if (!geoCache.has(meta.file)) {
      geoCache.set(meta.file, fetch(`models/geo/${meta.file}.bin`).then((r) => r.arrayBuffer()).then((buf) => {
        const nv = meta.nv, ni = meta.ni;
        const p16 = new Int16Array(buf, 0, nv * 3);
        let off = nv * 3 * 2; off += off % 4;
        const uv = new Float32Array(buf, off, nv * 2);
        const idx = new Uint32Array(buf, off + nv * 8, ni);
        const pos = new Float32Array(nv * 3);
        for (let i = 0; i < pos.length; i++) pos[i] = p16[i] * meta.scale;
        return { pos, uv, idx };
      }));
    }
    return geoCache.get(meta.file);
  }
  function getTex(name) {
    if (!texCache.has(name)) {
      texCache.set(name, fetch(`models/tex/${name}.tex`).then((r) => r.arrayBuffer()).then(decodeTex).catch(() => null));
    }
    return texCache.get(name);
  }
  // a layer piece: colour from one texture, opacity from its mask (or opaque without one)
  const pieceCache = new Map();
  function getPiece(texName, maskName) {
    const key = texName + '|' + (maskName || '');
    if (!pieceCache.has(key)) {
      pieceCache.set(key, Promise.all([getTex(texName), maskName ? getTex(maskName) : null]).then(([t, m]) => {
        if (!t) return null;
        const c = document.createElement('canvas');
        c.width = t.width; c.height = t.height;
        const px = new Uint8ClampedArray(t.data);
        let alpha = null;
        if (m) {
          if (m.width === t.width && m.height === t.height) alpha = m.data;
          else {
            const mc = document.createElement('canvas'); mc.width = m.width; mc.height = m.height;
            mc.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(m.data), m.width, m.height), 0, 0);
            const sc = document.createElement('canvas'); sc.width = t.width; sc.height = t.height;
            const sx = sc.getContext('2d'); sx.drawImage(mc, 0, 0, t.width, t.height);
            alpha = sx.getImageData(0, 0, t.width, t.height).data;
          }
        }
        for (let i = 3; i < px.length; i += 4) px[i] = alpha ? alpha[i - 3] : 255;
        c.getContext('2d').putImageData(new ImageData(px, t.width, t.height), 0, 0);
        return c;
      }));
    }
    return pieceCache.get(key);
  }

  function pick(d, sel) {
    // per slot the first row whose labels match; else the first that matches its first label
    const best = new Map(), loose = new Map();
    for (const [slot, disp, l0, v0, l1, v1] of d.rows) {
      if (sel[l0] !== v0) continue;
      if (!loose.has(slot)) loose.set(slot, disp);
      if ((!l1 || sel[l1] === v1) && !best.has(slot)) best.set(slot, disp);
    }
    for (const [s, v] of loose) if (!best.has(s)) best.set(s, v);
    return [...best.entries()].map(([slot, id]) => ({ slot, id, e: d.displays[id] })).filter((x) => x.e);
  }

  async function update() {
    const my = ++token;
    if (!renderer) return;
    status = de ? 'Lädt Modell …' : 'Loading model …';
    const d = await getDoc(race, gender);
    if (my !== token) return;
    if (!d) { missing = true; status = ''; return; }
    missing = false;
    const sel = {};
    for (const [k, v] of Object.entries(labels || {})) sel[+k] = v;
    const chosen = pick(d, sel);
    const meshes = new Set(chosen.flatMap((c) => c.e.mesh || []));
    // a Draken's own horns (body part 96) give way to horns from a model
    const hideParts = new Set(chosen.some((c) => c.slot === 27 && c.e.m) ? [96] : []);
    const parts = [d.body, ...chosen.filter((c) => c.e.m && d.parts[c.e.m]).map((c) => d.parts[c.e.m])];
    const geos = await Promise.all(parts.map(getGeo));
    // skin atlas, layer by layer in slot order
    const order = (s) => { const i = SLOT_ORDER.indexOf(s); return i < 0 ? 99 : i; };
    const layers = chosen.filter((c) => c.e.tex).sort((a, b) => order(a.slot) - order(b.slot));
    const rect = Object.fromEntries(d.layout.map(([id, x0, y0, x1, y1]) => [id, [x0, y0, x1 - x0, y1 - y0]]));
    // a layer with a mask only touches the regions its mask covers
    const imgs = await Promise.all(layers.map((c) => Promise.all(Object.entries(c.e.tex)
      .filter(([reg]) => !c.e.mask || c.e.mask[reg])
      .map(async ([reg, name]) => [reg, await getPiece(name, c.e.mask?.[reg])]))));
    if (my !== token) return;
    const ctx = atlasCanvas.getContext('2d');
    ctx.fillStyle = '#7d7468'; ctx.fillRect(0, 0, 1024, 1024);
    for (const list of imgs) for (const [reg, c] of list) if (c && rect[reg]) ctx.drawImage(c, ...rect[reg]);
    atlasTex.needsUpdate = true;
    // meshes
    while (root.children.length) { const m = root.children.pop(); m.geometry.dispose(); }
    let faceBox = null;
    const faceFile = chosen.find((c) => c.slot === 25 && c.e.m)?.e.m;
    parts.forEach((meta, i) => {
      const g = geos[i];
      const idx = [];
      for (const [start, count, mesh, part] of meta.subs) {
        if (mesh && !meshes.has(mesh) && !HAT_HAIR.has(mesh)) continue;
        if (i === 0 && hideParts.has(part)) continue;
        for (let k = start; k < start + count; k++) idx.push(g.idx[k]);
      }
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.BufferAttribute(g.pos, 3));
      geo.setAttribute('uv', new THREE.BufferAttribute(g.uv, 2));
      geo.setIndex(idx);
      geo.computeVertexNormals();
      root.add(new THREE.Mesh(geo, material));
      if (meta.file === faceFile) { geo.computeBoundingBox(); faceBox = geo.boundingBox.clone(); }
    });
    headBox = faceBox;
    if (docKey !== bodyBox?.key) {
      const box = new THREE.Box3().setFromObject(root.children[0]);
      bodyBox = { key: docKey, box };
      frame('body');
    }
    status = '';
  }

  function frame(what) {
    if (!bodyBox) return;
    const b = bodyBox.box, size = b.getSize(new THREE.Vector3()), c = b.getCenter(new THREE.Vector3());
    if (what === 'face') {
      const hb = headBox || new THREE.Box3(new THREE.Vector3(b.min.x, b.max.y - size.y * 0.25, b.min.z), b.max.clone());
      const hc = hb.getCenter(new THREE.Vector3()), hs = hb.getSize(new THREE.Vector3());
      const r = Math.max(hs.x, hs.y, 0.2);
      controls.target.copy(hc);
      camera.position.copy(hc).addScaledVector(new THREE.Vector3(0.18, 0.05, 1).normalize(), r * 3.4);
    } else {
      const fov = THREE.MathUtils.degToRad(camera.fov) / 2;
      const fit = Math.max(size.y / 2, size.x / 2 / camera.aspect) / Math.tan(fov) * 1.12 + size.z / 2;
      const dir = new THREE.Vector3(0.25, 0.06, 1).normalize();
      controls.target.copy(c);
      camera.position.copy(c).addScaledVector(dir, fit);
    }
    controls.update();
  }

  onMount(() => {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(2, window.devicePixelRatio));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    host.appendChild(renderer.domElement);
    scene = new THREE.Scene();
    camera = new THREE.PerspectiveCamera(32, 1, 0.05, 100);
    controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.minDistance = 0.4; controls.maxDistance = 20;
    scene.add(new THREE.HemisphereLight(0xdfe8ff, 0x3a3226, 1.6));
    const key = new THREE.DirectionalLight(0xffffff, 2.2); key.position.set(2, 4, 5); scene.add(key);
    const rim = new THREE.DirectionalLight(0x9fe9ff, 1.2); rim.position.set(-3, 2, -4); scene.add(rim);
    root = new THREE.Group(); scene.add(root);
    const floor = new THREE.Mesh(new THREE.CircleGeometry(1.6, 48), new THREE.MeshBasicMaterial({ color: 0x22d3c5, transparent: true, opacity: 0.08 }));
    floor.rotation.x = -Math.PI / 2; scene.add(floor);
    atlasCanvas = document.createElement('canvas'); atlasCanvas.width = atlasCanvas.height = 1024;
    atlasTex = new THREE.CanvasTexture(atlasCanvas);
    atlasTex.flipY = false; atlasTex.colorSpace = THREE.SRGBColorSpace; atlasTex.anisotropy = 4;
    material = new THREE.MeshStandardMaterial({ map: atlasTex, roughness: 0.75, metalness: 0, side: THREE.DoubleSide });
    const resize = () => {
      const w = host.clientWidth, h = host.clientHeight;
      renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
    };
    const ro = new ResizeObserver(resize); ro.observe(host); resize();
    renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); });
    update();
    return () => { ro.disconnect(); renderer.setAnimationLoop(null); renderer.dispose(); controls.dispose(); };
  });

  $effect(() => { race; gender; JSON.stringify(labels); if (renderer) update(); });
</script>

<div class="view">
  <div class="canvas" bind:this={host}></div>
  {#if status}<div class="status">{status}</div>{/if}
  {#if missing}
    <div class="missing">{de ? 'Für diese Kombination gibt es noch keine Modelldaten. Baue die Daten mit build_all.py neu.' : 'No model data for this combination yet. Rebuild the data with build_all.py.'}</div>
  {/if}
  <div class="cams">
    <button onclick={() => frame('body')}>{de ? 'Körper' : 'Body'}</button>
    <button onclick={() => frame('face')}>{de ? 'Gesicht' : 'Face'}</button>
  </div>
  <p class="hint">{de ? 'Ziehen dreht, Mausrad zoomt, Rechtsklick verschiebt. Körperbau und Gesichtsregler fehlen noch.' : 'Drag to rotate, wheel to zoom, right-drag to pan. Body type and face sliders are not shown yet.'}</p>
</div>

<style>
  .view { position: relative; }
  .canvas { width: 100%; aspect-ratio: 4 / 5; border-radius: 12px; overflow: hidden;
    background: radial-gradient(ellipse at 50% 35%, color-mix(in srgb, var(--accent) 14%, var(--surface-2)), var(--bg) 75%); }
  .canvas :global(canvas) { width: 100%; height: 100%; display: block; cursor: grab; }
  .status, .missing { position: absolute; left: 50%; top: 45%; transform: translate(-50%, -50%); color: var(--muted); font-size: .9rem; text-align: center; max-width: 80%; }
  .cams { position: absolute; top: .6rem; right: .6rem; display: flex; gap: .35rem; }
  .cams button { border: 1px solid var(--line); background: color-mix(in srgb, var(--bg) 75%, transparent); color: var(--text-2); border-radius: 8px; padding: .3rem .65rem; cursor: pointer; font-size: .82rem; backdrop-filter: blur(6px); }
  .cams button:hover { color: var(--accent); border-color: var(--accent); }
  .hint { margin: .5rem 0 0; color: var(--muted); font-size: .78rem; }
</style>
