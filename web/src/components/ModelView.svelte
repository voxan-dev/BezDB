<script>
  import { D } from '../lib/base.js';
  import { tx } from '../lib/i18n.js';
  // 3D view of a mount, pet, decor or item model (objects/, built by pipeline/build_objects.py)
  import { onMount } from 'svelte';
  import * as THREE from 'three';
  import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
  import { decodeTex } from '../lib/wstex.js';
  import { app } from '../lib/state.svelte.js';
  import { light3D } from '../lib/device.js';

  let { kind, id, bare = false, spin = false, height = null } = $props();
  const de = $derived(app.lang === 'de');
  let host, renderer, scene, camera, controls, root;
  let dirty = true;   // the picture needs drawing again
  let state = $state('loading'); // loading | ok | none
  let token = 0;

  let indexP = null;
  const index = () => (indexP ||= fetch(D + 'objects/index.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null));
  const texCache = new Map();
  const decodeUrl = (t) => fetch(`${D}objects/tex/${t}.tex`).then((r) => r.arrayBuffer()).then(decodeTex).catch(() => null);
  // hoverboards: pieces [x, y, w, h, colour, decal, dye] on a 1024 atlas; the dye map's value band picks one of
  // the colour set's three armor-ramp rows (r), sampled at the pixel's brightness
  // decalsOnly: the board's decal quads get an atlas of just the decal pieces on a clear background
  async function atlas({ p: pieces, r: rows }, decalsOnly = false) {
    const c = document.createElement('canvas'); c.width = c.height = 1024;
    const x = c.getContext('2d');
    if (!decalsOnly) { x.fillStyle = '#808080'; x.fillRect(0, 0, 1024, 1024); }
    const [ramp, ...imgs] = await Promise.all([rows ? decodeUrl('dyeramp-armor') : null,
      ...pieces.flatMap(([, , , , t, , dy]) => [decodeUrl(t), rows && dy ? decodeUrl(dy) : null])]);
    const fit = (m, w, h) => {
      const mc = document.createElement('canvas'); mc.width = m.width; mc.height = m.height;
      mc.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(m.data), m.width, m.height), 0, 0);
      const sc = document.createElement('canvas'); sc.width = w; sc.height = h;
      const sx = sc.getContext('2d'); sx.drawImage(mc, 0, 0, w, h);
      return sx.getImageData(0, 0, w, h).data;
    };
    pieces.forEach(([px, py, w, h, , decal], i) => {
      const t = imgs[2 * i], dye = imgs[2 * i + 1];
      if (!t || (decalsOnly && !decal)) return;
      const d = new Uint8ClampedArray(t.data);
      if (!decal) for (let k = 3; k < d.length; k += 4) d[k] = 255;
      else {
        // decal alpha is stored low (GoGo: at most ~76): stretched to full opacity
        let mx = 1;
        for (let k = 3; k < d.length; k += 4) mx = Math.max(mx, d[k]);
        for (let k = 3; k < d.length; k += 4) d[k] = Math.min(255, (d[k] * 255) / mx);
      }
      if (dye && ramp) {
        const dw = fit(dye, t.width, t.height), rw = ramp.width - 1, rd = ramp.data;
        for (let k = 0; k < d.length; k += 4) {
          const l = Math.round(((0.299 * d[k] + 0.587 * d[k + 1] + 0.114 * d[k + 2]) / 255) * rw);
          // one 8-bit channel: the value band picks the dye channel (about 32, 136, 200)
          const v = dw[k];
          if (v < 16) continue;
          const row = rows[v < 88 ? 0 : v < 168 ? 1 : 2];
          if (row < 0 || row >= ramp.height) continue;
          const o = (row * ramp.width + l) * 4;
          d[k] = rd[o]; d[k + 1] = rd[o + 1]; d[k + 2] = rd[o + 2];
        }
      }
      const pc = document.createElement('canvas'); pc.width = t.width; pc.height = t.height;
      pc.getContext('2d').putImageData(new ImageData(d, t.width, t.height), 0, 0);
      x.drawImage(pc, px, py, w, h);
    });
    return { width: 1024, height: 1024, data: x.getImageData(0, 0, 1024, 1024).data };
  }
  function texture(name, keepAlpha = false) {
    const key = JSON.stringify(name) + (keepAlpha ? '+a' : '');
    if (!texCache.has(key)) {
      // hoverboard pieces ({p, r}) are put together here
      const pieces = typeof name === 'object';
      texCache.set(key, (pieces ? atlas(name, keepAlpha) : fetch(`${D}objects/tex/${name}.tex`).then((r) => r.arrayBuffer()).then(decodeTex)).then((t) => {
        const px = new Uint8ClampedArray(t.data);
        if (!keepAlpha) for (let i = 3; i < px.length; i += 4) px[i] = 255; // alpha holds material data, not opacity (decals: opacity)
        else if (!pieces) {
          // opacity is often stored low (chain-link fence: at most ~122): stretched to the full range
          let mx = 1;
          for (let i = 3; i < px.length; i += 4) mx = Math.max(mx, px[i]);
          if (mx < 200) for (let i = 3; i < px.length; i += 4) px[i] = Math.min(255, (px[i] * 255) / mx);
        }
        // "dark": nearly all black (snowflakes on black), not just a dark skin (Equivar (Midnight))
        let black = 0;
        for (let i = 0; i < px.length; i += 64) if (px[i] + px[i + 1] + px[i + 2] < 30) black++;
        const dark = black > (px.length / 64) * 0.85;
        const tx = new THREE.DataTexture(px, t.width, t.height, THREE.RGBAFormat);
        tx.colorSpace = THREE.SRGBColorSpace; tx.wrapS = tx.wrapT = THREE.RepeatWrapping;
        tx.generateMipmaps = true; tx.minFilter = THREE.LinearMipmapLinearFilter; tx.anisotropy = 4;
        tx.needsUpdate = true; tx.userData.dark = dark;
        return tx;
      }).catch(() => null));
    }
    return texCache.get(key);
  }

  // a normal map whose alpha is a cut-out mask (mostly opaque, a few % fully clear: Equivar mane strands,
  // leg fringes) becomes an alpha map; other normal maps (alpha = something else) give null
  const cutCache = new Map();
  const drift = new Set(); // snow textures, scrolled every frame
  function cutMask(name, force = false) {
    const ck = name + (force ? '!' : '');
    if (!cutCache.has(ck)) cutCache.set(ck, decodeUrl(name).then((t) => {
      if (!t) return null;
      const d = t.data, n = d.length / 4;
      let clear = 0, solid = 0;
      for (let k = 3; k < d.length; k += 4) { if (d[k] < 16) clear++; else if (d[k] > 239) solid++; }
      if (!force && (clear < n * 0.003 || solid < n * 0.6 || clear + solid < n * 0.97)) return null;
      const px = new Uint8Array(d.length);
      for (let k = 0; k < d.length; k += 4) px[k] = px[k + 1] = px[k + 2] = px[k + 3] = d[k + 3];
      const tx = new THREE.DataTexture(px, t.width, t.height, THREE.RGBAFormat);
      tx.wrapS = tx.wrapT = THREE.RepeatWrapping; tx.generateMipmaps = true; tx.minFilter = THREE.LinearMipmapLinearFilter; tx.needsUpdate = true;
      return tx;
    }));
    return cutCache.get(ck);
  }

  async function load() {
    const my = ++token;
    state = 'loading';
    const idx = await index();
    const key = idx?.[kind]?.[id];
    if (!key) { if (my === token) state = 'none'; return; }
    const [meta, buf] = await Promise.all([
      fetch(`${D}objects/m/${key}.json`, { cache: "no-cache" }).then((r) => r.json()),
      fetch(`${D}objects/geo/${key}.bin`, { cache: "no-cache" }).then((r) => r.arrayBuffer()),
    ]).catch(() => [null, null]);
    if (!meta || my !== token) { if (my === token) state = 'none'; return; }
    const nv = meta.nv, ni = meta.ni;
    const p16 = new Int16Array(buf, 0, nv * 3);
    let off = nv * 3 * 2; off += off % 4;
    const uv = new Float32Array(buf, off, nv * 2);
    const all = new Uint32Array(buf, off + nv * 8, ni);
    const pos = new Float32Array(nv * 3);
    for (let i = 0; i < pos.length; i++) pos[i] = p16[i] * meta.scale;
    const decalSet = new Set(meta.decal || []);
    // fx: the display's extra FX meshes (Primal Strider's crystals, glow pieces): see-through
    const fxSet = new Set(meta.fx || []);
    // acut: cut out by the colour texture's own alpha (chain-link fence)
    const acutSet = new Set(meta.acut || []);
    const [maps, lut] = await Promise.all([Promise.all(meta.tex.map((t, i) => (t ? texture(t, decalSet.has(i) || (acutSet.has(i) && !(meta.nrm || {})[i])) : null))), meta.lut ? lutTexture(meta.lut.t) : null]);
    const nrm = meta.nrm || {};
    const cuts = await Promise.all(meta.tex.map((t, i) => (nrm[i] ? cutMask(nrm[i], acutSet.has(i)) : null)));
    if (my !== token) return;
    const lutOn = new Set(lut ? meta.lut.m : []);
    // a material without a colour texture is mostly glass or a shield (Orbitron ball): drawn see-through
    // decal layers: drawn over the base with their alpha, pulled forward against z-fighting
    const decalOpts = { transparent: true, alphaTest: 0.03, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4 };
    // FX layers (lightning, glow): light added on top, black stays see-through
    const addSet = new Set(meta.add || []);
    // mode-1 materials with a dark texture (snowflakes): light added on top, drifting downwards
    const b1Set = new Set(meta.b1 || []);
    const glow = (i, m) => m && (addSet.has(i) || (b1Set.has(i) && m.userData.dark));
    drift.clear();
    maps.forEach((m, i) => { if (m && b1Set.has(i) && m.userData.dark) drift.add(m); });
    const mats = maps.map((m, i) => glow(i, m) ? new THREE.MeshBasicMaterial({ map: m, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, side: THREE.DoubleSide, toneMapped: false })
      : new THREE.MeshStandardMaterial(m ? { map: m, roughness: 0.75, metalness: 0.05, side: THREE.DoubleSide, ...(lutOn.has(i) ? { onBeforeCompile: withLut(lut) } : {}), ...(decalSet.has(i) ? decalOpts : {}), ...(fxSet.has(i) ? { transparent: true, opacity: 0.78, depthWrite: false } : {}), ...(cuts[i] ? { alphaMap: cuts[i], alphaTest: 0.5 } : {}), ...(acutSet.has(i) ? { alphaTest: 0.5 } : {}) }
      : { color: 0xe8f6ff, roughness: 0.05, metalness: 0.1, transparent: true, opacity: 0.1, depthWrite: false, side: THREE.DoubleSide }));
    if (!mats.length) mats.push(new THREE.MeshStandardMaterial({ color: 0x8a8580 }));
    const idx2 = [], geo = new THREE.BufferGeometry();
    // double-sided props repeat each triangle with the opposite winding: their normals would cancel
    // out to zero (black), so each triangle is kept once (the material draws both sides anyway)
    const seen = new Set();
    for (const [start, count, mat] of meta.subs) {
      const first = idx2.length;
      for (let k = start; k + 2 < start + count; k += 3) {
        const a = all[k], b = all[k + 1], c = all[k + 2];
        const key = mat + ':' + [a, b, c].sort((x, y) => x - y).join(',');
        if (seen.has(key)) continue;
        seen.add(key);
        idx2.push(a, b, c);
      }
      geo.addGroup(first, idx2.length - first, Math.min(mat, mats.length - 1));
    }
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(uv), 2));
    geo.setIndex(idx2);
    geo.computeVertexNormals();
    while (root.children.length) { const m = root.children.pop(); m.geometry.dispose(); }
    root.add(new THREE.Mesh(geo, mats));
    // frame the model
    // bounds of the drawn vertices only (the buffer also holds hidden variants)
    // pieces lying far away from the biggest one (markers, effects) are not drawn
    const boxes = meta.subs.map(([start, count]) => {
      const bb = new THREE.Box3(), v = new THREE.Vector3();
      for (let k = start; k < start + count; k++) bb.expandByPoint(v.set(pos[3 * all[k]], pos[3 * all[k] + 1], pos[3 * all[k] + 2]));
      return bb;
    });
    const main = boxes[meta.subs.reduce((bi, s, i) => (s[1] > meta.subs[bi][1] ? i : bi), 0)];
    const mc = main.getCenter(new THREE.Vector3()), mr = Math.max(main.getSize(new THREE.Vector3()).length(), 0.01);
    const b = new THREE.Box3();
    geo.groups.forEach((g, i) => {
      if (boxes[i].getCenter(new THREE.Vector3()).distanceTo(mc) > mr * 2.5) g.count = 0;
      else b.union(boxes[i]);
    });
    const c = b.getCenter(new THREE.Vector3()), size = b.getSize(new THREE.Vector3());
    const r = Math.max(size.x, size.y, size.z) || 1;
    controls.target.copy(c);
    camera.near = r / 100; camera.far = r * 50; camera.updateProjectionMatrix();
    camera.position.copy(c).addScaledVector(new THREE.Vector3(0.8, 0.45, 1).normalize(), r * 1.9);
    controls.minDistance = r * 0.2; controls.maxDistance = r * 8;
    controls.update();
    dirty = true;
    state = 'ok';
  }


  // colour variants (Grinder (Blue) …): the display's 16x16x16 colour LUT, applied to the sRGB texture colour
  const lutTexture = (name) => fetch(`${D}objects/tex/${name}.bin`).then((r) => (r.ok ? r.arrayBuffer() : null)).then((b) => {
    if (!b) return null;
    const t = new THREE.Data3DTexture(new Uint8Array(b), 16, 16, 16);
    t.format = THREE.RGBAFormat; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true;
    return t;
  }).catch(() => null);
  const withLut = (lut) => (sh) => {
    sh.uniforms.uLut = { value: lut };
    sh.fragmentShader = 'uniform highp sampler3D uLut;\n' + sh.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
      vec3 sc = pow(clamp(diffuseColor.rgb, 0., 1.), vec3(1. / 2.2));
      sc = texture(uLut, sc * (15. / 16.) + .5 / 16.).rgb;
      diffuseColor.rgb = pow(sc, vec3(2.2));`);
  };

  onMount(() => {
    const light = light3D();
    renderer = new THREE.WebGLRenderer({ antialias: !light, alpha: true, powerPreference: light ? 'low-power' : 'default' });
    renderer.setPixelRatio(Math.min(light ? 1.5 : 2, window.devicePixelRatio));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    // closer to the game's look: filmic tone curve, warm sun, neutral sky (no coloured rim light)
    renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
    host.appendChild(renderer.domElement);
    scene = new THREE.Scene();
    camera = new THREE.PerspectiveCamera(32, 1, 0.05, 100);
    controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    if (spin) { controls.autoRotate = true; controls.autoRotateSpeed = 1.6; controls.addEventListener('start', () => (controls.autoRotate = false)); }
    scene.add(new THREE.HemisphereLight(0xf3f0ea, 0x2c2a26, 1.6));
    const keyL = new THREE.DirectionalLight(0xfff0dc, 2.6); keyL.position.set(2, 4, 5); scene.add(keyL);
    const rim = new THREE.DirectionalLight(0xe6ecf5, 0.7); rim.position.set(-3, 2, -4); scene.add(rim);
    root = new THREE.Group(); scene.add(root);
    const resize = () => {
      const w = host.clientWidth, h = host.clientHeight;
      renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); dirty = true;
    };
    const ro = new ResizeObserver(resize); ro.observe(host); resize();
    // draw only when something moves (turning, damping after a drag, snow, a new model) and only while
    // the view is on screen and the tab is visible: an idle model costs no frames
    controls.addEventListener('change', () => (dirty = true));
    const frame = () => {
      for (const t of drift) t.offset.y += 0.0015;
      controls.update();
      if (dirty || drift.size || controls.autoRotate) { renderer.render(scene, camera); dirty = false; }
    };
    let onScreen = true;
    const run = () => renderer.setAnimationLoop(onScreen && !document.hidden ? frame : null);
    const io = new IntersectionObserver(([e]) => { onScreen = e.isIntersecting; run(); }); io.observe(host);
    document.addEventListener('visibilitychange', run);
    run();
    return () => { ro.disconnect(); io.disconnect(); document.removeEventListener('visibilitychange', run); renderer.setAnimationLoop(null); renderer.dispose(); controls.dispose(); };
  });

  $effect(() => { kind; id; if (renderer) load(); });
</script>

<section class="mv" class:card={!bare} class:bare class:hidden={state === 'none'}>
  {#if !bare}<h2>{tx('3D-Modell', '3D model', 'Modèle 3D')}</h2>{/if}
  <div class="canvas" bind:this={host} style={height ? `height:${height}` : ""}></div>
  {#if state === 'loading'}<div class="status">{tx('Lädt Modell …', 'Loading model …', 'Chargement du modèle …')}</div>{/if}
  {#if !spin}<p class="hint">{tx('Ziehen dreht, Mausrad zoomt, Rechtsklick verschiebt.', 'Drag to rotate, wheel to zoom, right-drag to pan.', 'Glisser pour tourner, molette pour zoomer, clic droit pour déplacer.')}</p>{/if}
</section>

<style>
  .mv { position: relative; }
  .hidden { display: none; }
  .bare .canvas { aspect-ratio: auto; height: clamp(300px, 46vh, 520px); background: transparent; }
  .bare .hint { text-align: right; }
  .canvas { width: 100%; aspect-ratio: 4 / 3; border-radius: var(--r); overflow: hidden;
    background: radial-gradient(ellipse at 50% 35%, color-mix(in srgb, var(--accent) 14%, var(--surface-2)), var(--bg) 75%); }
  .canvas :global(canvas) { width: 100%; height: 100%; display: block; cursor: grab; }
  .status { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); color: var(--muted); font-size: .9rem; }
  .hint { color: var(--muted); font-size: .78rem; margin: .5rem 0 0; }
</style>
