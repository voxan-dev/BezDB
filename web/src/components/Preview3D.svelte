<script>
  import { D } from '../lib/base.js';
  import { tx } from '../lib/i18n.js';
  // Live 3D preview of a character: the race's body model plus the models of the chosen
  // options, all textured with one skin atlas put together from the options' region textures.
  // Data from pipeline/build_models.py (models/*.json, geo/*.bin, tex/*.tex).
  import { onMount } from 'svelte';
  import * as THREE from 'three';
  import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
  import { decodeTex } from '../lib/wstex.js';
  import { app } from '../lib/state.svelte.js';

  let { race, gender, labels, face = {}, outfit = null, items = null, weapon = null, compact = false } = $props();
  // weapon: {id, l} of the equipped weapon (equipper): its item model (objects/) in the right hand, l = also in the left  // compact: no buttons/hint (equipper)
  // items: equipped item ids (equipper): their armor is shown instead of a creation outfit
  //  // outfit: [classId, gear set 0-2]
  const de = $derived(app.lang === 'de');

  let host = $state();
  let status = $state('');
  let missing = $state(false);
  let renderer, scene, camera, controls, root, atlasCanvas, atlasTex, material, armorCanvas, armorTex, armorMaterial;
  let doc = null, docKey = '';
  const geoCache = new Map(), texCache = new Map();
  let index = null;
  let bodyBox = null, headBox = null;
  let token = 0;
  let stand = $state(true);   // in-game stand pose, else the model's base pose
  let current = [];           // [{meta, g, geo, body}] of the shown model
  let bodyType = null;        // [index 0-5 = A-F, weight]

  const SLOT_ORDER = [24, 25, 26, 27, 28, 39];

  // ---- weapon: the item's model from objects/ (build_objects.py), held at ATT_HAND_RT / ATT_HAND_LF ----
  const HAND_RT = 59, HAND_LF = 58;
  const FLIP = new THREE.Matrix4().makeRotationY(Math.PI);   // half turn in the hand so pistols and resonators point forward
  let objIdx = null, wroot = null, wtoken = 0;
  const wCache = new Map(), otexCache = new Map();
  const objIndex = () => (objIdx ||= fetch(D + 'objects/index.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null));
  function objTex(name) {
    if (!otexCache.has(name)) otexCache.set(name, fetch(`${D}objects/tex/${name}.tex`).then((r) => r.arrayBuffer()).then(decodeTex).then((t) => {
      if (!t) return null;
      const px = new Uint8ClampedArray(t.data);
      for (let i = 3; i < px.length; i += 4) px[i] = 255; // alpha holds material data, not opacity
      const x = new THREE.DataTexture(px, t.width, t.height, THREE.RGBAFormat);
      x.colorSpace = THREE.SRGBColorSpace; x.wrapS = x.wrapT = THREE.RepeatWrapping;
      x.generateMipmaps = true; x.minFilter = THREE.LinearMipmapLinearFilter; x.needsUpdate = true;
      return x;
    }).catch(() => null));
    return otexCache.get(name);
  }
  function getWeapon(id) {
    if (!wCache.has(id)) wCache.set(id, (async () => {
      const key = (await objIndex())?.items?.[id];
      if (!key) return null;
      const [meta, buf] = await Promise.all([
        fetch(`${D}objects/m/${key}.json`).then((r) => r.json()),
        fetch(`${D}objects/geo/${key}.bin`).then((r) => r.arrayBuffer()),
      ]).catch(() => [null, null]);
      if (!meta) return null;
      const nv = meta.nv, p16 = new Int16Array(buf, 0, nv * 3);
      let off = nv * 6; off += off % 4;
      const uv = new Float32Array(buf, off, nv * 2), all = new Uint32Array(buf, off + nv * 8, meta.ni);
      const pos = new Float32Array(nv * 3);
      for (let i = 0; i < pos.length; i++) pos[i] = p16[i] * meta.scale;
      const maps = await Promise.all(meta.tex.map((t) => (typeof t === 'string' ? objTex(t) : null)));
      const skip = new Set([...(meta.fx || []), ...(meta.add || [])]);
      const mats = maps.map((m) => new THREE.MeshStandardMaterial(m ? { map: m, roughness: 0.6, metalness: 0.15, side: THREE.DoubleSide } : { color: 0x9a948c, roughness: 0.5, side: THREE.DoubleSide }));
      if (!mats.length) mats.push(new THREE.MeshStandardMaterial({ color: 0x9a948c }));
      // pieces far from the biggest one (markers, effects, hidden variants) stay out, like the item page
      const box = (start, count) => { const b = new THREE.Box3(), v = new THREE.Vector3(); for (let k = start; k < start + count; k++) b.expandByPoint(v.set(pos[3 * all[k]], pos[3 * all[k] + 1], pos[3 * all[k] + 2])); return b; };
      const boxes = meta.subs.map(([st, n]) => box(st, n));
      const mi = meta.subs.reduce((bi, x, i) => (x[1] > meta.subs[bi][1] ? i : bi), 0);
      const mc = boxes[mi].getCenter(new THREE.Vector3()), mr = Math.max(boxes[mi].getSize(new THREE.Vector3()).length(), 0.01);
      const idx = [], geo = new THREE.BufferGeometry();
      meta.subs.forEach(([st, n, mat], i) => {
        if (skip.has(mat) || boxes[i].getCenter(new THREE.Vector3()).distanceTo(mc) > mr * 2.5) return;
        const first = idx.length;
        for (let k = st; k < st + n; k++) idx.push(all[k]);
        geo.addGroup(first, idx.length - first, Math.min(mat, mats.length - 1));
      });
      geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      geo.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(uv), 2));
      geo.setIndex(idx);
      geo.computeVertexNormals();
      // long axis: from the grip (the model's origin) to the farthest drawn point (blade or barrel tip)
      const dir = new THREE.Vector3();
      let far = 0;
      for (const k of idx) {
        const x = pos[3 * k], y = pos[3 * k + 1], z = pos[3 * k + 2], d2 = x * x + y * y + z * z;
        if (d2 > far) { far = d2; dir.set(x, y, z); }
      }
      const len = Math.sqrt(far);
      if (far) dir.normalize(); else dir.set(0, 0, 1);
      // and its widest direction across that axis (blade width, a psyblade's floating pieces)
      const kept = new THREE.Box3(), v = new THREE.Vector3(), wide = new THREE.Vector3(1, 0, 0);
      let wmax = 0;
      for (const k of idx) {
        v.set(pos[3 * k], pos[3 * k + 1], pos[3 * k + 2]);
        kept.expandByPoint(v);
        const perp = v.clone().addScaledVector(dir, -v.dot(dir)), l2 = perp.lengthSq();
        if (l2 > wmax) { wmax = l2; wide.copy(perp); }
      }
      if (wmax) wide.normalize();
      return { geo, mats, dir, len, wide, center: kept.getCenter(new THREE.Vector3()) };
    })());
    return wCache.get(id);
  }
  async function showWeapon() {
    const my = ++wtoken;
    const w = weapon?.id ? await getWeapon(weapon.id) : null;
    if (my !== wtoken || !wroot) return;
    wroot.clear();
    if (w) {
      for (const bone of weapon.l ? [HAND_RT, HAND_LF] : [HAND_RT]) {
        const m = new THREE.Mesh(w.geo, w.mats);
        m.matrixAutoUpdate = false;
        m.userData.bone = bone;
        m.userData.dir = w.dir;
        m.userData.len = w.len;
        m.userData.center = w.center;
        m.userData.wide = w.wide;
        wroot.add(m);
      }
    }
    placeWeapon();
  }
  // a held model follows its hand bone of the current pose (the poses' root offset taken out, like the skin)
  function placeWeapon() {
    const d = doc;
    if (!wroot || !d?.body?.skel) return;
    const G = boneWorld(d.body.skel, stand ? 's' : 'd', bodyType);
    const o = d.body.skel[0].o;
    const back = o ? new THREE.Matrix4().makeTranslation(-o[0], -o[1], -o[2]) : new THREE.Matrix4();
    // one-handed weapons (pistols, claws, resonators, psyblades) sit in the hand bone's frame as the game
    // attaches them; two-handed swords and heavy guns (weapon.back) go on the back like a sheathed weapon:
    // diagonal, grip over the right shoulder (the body has no sheath bones; neck and spine give the place)
    const p = new THREE.Vector3(), q = new THREE.Quaternion(), sc = new THREE.Vector3();
    const box = bodyBox?.box;
    const height = box ? box.max.y - box.min.y : 2;
    const at = (id) => { const k = d.body.skel.findIndex((b) => b.id === id); return k < 0 ? null : new THREE.Vector3().setFromMatrixPosition(new THREE.Matrix4().copy(back).multiply(G[k])); };
    const neck = at(62), spine = at(1);
    for (const m of wroot.children) {
      const i = d.body.skel.findIndex((b) => b.id === m.userData.bone);
      m.visible = i >= 0;
      if (i < 0) continue;
      const hand = new THREE.Matrix4().copy(back).multiply(G[i]);
      if (weapon?.flip) hand.multiply(FLIP);
      if (weapon?.back && neck && spine && box) {
        if (m.userData.bone !== HAND_RT) { m.visible = false; continue; }
        hand.decompose(p, q, sc);
        const L = (m.userData.len || 1) * sc.x;
        const tip = new THREE.Vector3(0.42, -1, 0).normalize();   // towards the left hip (model faces +z)
        // the weapon's middle on the upper back, reaching diagonally across it
        const mid = neck.clone().lerp(spine, 0.5);
        mid.z = box.min.z - height * 0.05;
        const rot = new THREE.Quaternion().setFromUnitVectors(m.userData.dir, tip);
        // turn about the long axis so the widest side lies flat against the back, not through the body
        const w2 = m.userData.wide.clone().applyQuaternion(rot), flat = new THREE.Vector3().crossVectors(tip, new THREE.Vector3(0, 0, 1)).normalize();
        w2.addScaledVector(tip, -w2.dot(tip)).normalize();
        const ang = Math.atan2(new THREE.Vector3().crossVectors(w2, flat).dot(tip), w2.dot(flat));
        rot.premultiply(new THREE.Quaternion().setFromAxisAngle(tip, ang));
        const c = m.userData.center.clone().multiply(sc).applyQuaternion(rot);
        m.matrix.compose(mid.sub(c), rot, sc);
      } else if (m.userData.bone === HAND_LF) {
        // the left hand's attach frame is not a mirror of the right one (claws would lie along the
        // forearm): the left weapon is the right one mirrored across the body, moved to the left hand
        const ri = d.body.skel.findIndex((b) => b.id === HAND_RT);
        if (ri < 0) { m.matrix.copy(hand); continue; }
        const right = new THREE.Matrix4().copy(back).multiply(G[ri]);
        if (weapon?.flip) right.multiply(FLIP);
        const mir = new THREE.Matrix4().makeScale(-1, 1, 1).multiply(right);
        const pl = new THREE.Vector3().setFromMatrixPosition(hand), pm = new THREE.Vector3().setFromMatrixPosition(mir);
        m.matrix.copy(new THREE.Matrix4().makeTranslation(pl.x - pm.x, pl.y - pm.y, pl.z - pm.z).multiply(mir));
      } else m.matrix.copy(hand);
    }
  }

  async function getIndex() {
    if (!index) index = fetch(D + 'models/index.json').then((r) => (r.ok ? r.json() : [])).catch(() => []);
    return index;
  }
  async function getDoc(r, g) {
    const key = `${r}-${g}`;
    if (key === docKey && doc) return doc;
    const entry = (await getIndex()).find((e) => e.race === r && e.sex === g);
    if (!entry) return null;
    const d = await (await fetch(`${D}models/${entry.file}.json`)).json();
    doc = d; docKey = key;
    return d;
  }
  // armor of all armor items: <race>-<sex>-gear.json (displays + parts) and item id -> ItemDisplay id
  let gearDoc = null, gearKey = '', itemDisp = null;
  async function getGear(r, g) {
    const key = `${r}-${g}`;
    if (key === gearKey && gearDoc) return gearDoc;
    const entry = (await getIndex()).find((e) => e.race === r && e.sex === g);
    if (!entry) return null;
    if (!itemDisp) itemDisp = fetch(D + 'models/itemdisp.json').then((x) => (x.ok ? x.json() : {})).catch(() => ({}));
    const [gd] = await Promise.all([fetch(`${D}models/${entry.file}-gear.json`).then((x) => (x.ok ? x.json() : null)).catch(() => null), itemDisp]);
    gearDoc = gd; gearKey = key;
    return gd;
  }
  function getGeo(meta) {
    if (!geoCache.has(meta.file)) {
      geoCache.set(meta.file, fetch(`${D}models/geo/${meta.file}.bin`).then((r) => r.arrayBuffer()).then((buf) => {
        const nv = meta.nv, ni = meta.ni;
        const p16 = new Int16Array(buf, 0, nv * 3);
        let off = nv * 3 * 2; off += off % 4;
        const uv = new Float32Array(buf, off, nv * 2);
        const idx = new Uint32Array(buf, off + nv * 8, ni);
        const pos = new Float32Array(nv * 3);
        for (let i = 0; i < pos.length; i++) pos[i] = p16[i] * meta.scale;
        // per vertex 4 bone numbers, then 4 weights (0-255)
        const sOff = off + nv * 8 + ni * 4;
        const skin = meta.skin && buf.byteLength >= sOff + nv * 8
          ? { b: new Uint8Array(buf, sOff, nv * 4), w: new Uint8Array(buf, sOff + nv * 4, nv * 4) } : null;
        return { pos, uv, idx, skin };
      }));
    }
    return geoCache.get(meta.file);
  }
  // true when every vertex of an index range sits at uv (0, 0)
  function noUv(g, start, count) {
    for (let k = start; k < start + count; k++) { const v = g.idx[k]; if (g.uv[2 * v] || g.uv[2 * v + 1]) return false; }
    return true;
  }
  function getTex(name) {
    if (!texCache.has(name)) {
      texCache.set(name, fetch(`${D}models/tex/${name}.tex`).then((r) => r.arrayBuffer()).then(decodeTex).catch(() => null));
    }
    return texCache.get(name);
  }
  // a layer piece: colour from one texture, opacity from its mask (or opaque without one)
  const pieceCache = new Map();
  function getPiece(texName, maskName, dyeName, ramp) {
    const key = [texName, maskName, dyeName, ramp].join('|');
    if (!pieceCache.has(key)) {
      pieceCache.set(key, Promise.all([getTex(texName), maskName ? getTex(maskName) : null, dyeName ? getTex(dyeName) : null,
        dyeName ? getTex('dyeramp-skin') : null]).then(([t, m, dye, rampTex]) => {
        if (!t) return null;
        const c = document.createElement('canvas');
        c.width = t.width; c.height = t.height;
        const px = new Uint8ClampedArray(t.data);
        // masks and dye maps can come in another size than the colour: scale them to it
        const fit = (m) => {
          if (!m) return null;
          if (m.width === t.width && m.height === t.height) return m.data;
          const mc = document.createElement('canvas'); mc.width = m.width; mc.height = m.height;
          mc.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(m.data), m.width, m.height), 0, 0);
          const sc = document.createElement('canvas'); sc.width = t.width; sc.height = t.height;
          const sx = sc.getContext('2d'); sx.drawImage(mc, 0, 0, t.width, t.height);
          return sx.getImageData(0, 0, t.width, t.height).data;
        };
        const alpha = fit(m), dyeW = fit(dye);
        for (let i = 3; i < px.length; i += 4) px[i] = alpha ? alpha[i - 3] : 255;
        // dye: the dye map's weight blends towards the ramp row's shade at the pixel's brightness
        if (dyeW && rampTex && ramp < rampTex.height) {
          const row = ramp * rampTex.width * 4, rw = rampTex.width - 1, rd = rampTex.data;
          for (let i = 0; i < px.length; i += 4) {
            const w = dyeW[i] / 255;
            if (!w) continue;
            const l = Math.round(((0.299 * px[i] + 0.587 * px[i + 1] + 0.114 * px[i + 2]) / 255) * rw) * 4 + row;
            px[i] += (rd[l] - px[i]) * w; px[i + 1] += (rd[l + 1] - px[i + 1]) * w; px[i + 2] += (rd[l + 2] - px[i + 2]) * w;
          }
        }
        c.getContext('2d').putImageData(new ImageData(px, t.width, t.height), 0, 0);
        return c;
      }));
    }
    return pieceCache.get(key);
  }

  // ---- skeleton: bone matrices of a pose, body type and face sliders ----
  // local pose per bone: column-major 3x4 then own scale (scale does not pass to children)
  function boneWorld(skel, key, bt) {
    const M = [], G = [];
    const L = new THREE.Matrix4(), sv = new THREE.Vector3();
    for (let i = 0; i < skel.length; i++) {
      const b = skel[i], a = b[key];
      const t = [a[9], a[10], a[11]], s = [a[12], a[13], a[14]];
      const f = bt && b.bt ? b.bt[bt[0]] : null;
      if (f) for (let k = 0; k < 3; k++) { s[k] *= 1 + (f[k] - 1) * bt[1]; t[k] += f[3 + k] * bt[1]; }
      L.set(a[0], a[3], a[6], t[0], a[1], a[4], a[7], t[1], a[2], a[5], a[8], t[2], 0, 0, 0, 1);
      M[i] = b.p >= 0 ? M[b.p].clone().multiply(L) : L.clone();
      G[i] = M[i].clone().scale(sv.set(s[0], s[1], s[2]));
    }
    return G;
  }
  const restInv = new WeakMap();
  function bodySkin(body) {
    if (!restInv.has(body)) restInv.set(body, boneWorld(body.skel, 'd', null).map((m) => m.clone().invert()));
    const inv = restInv.get(body);
    // the vertices sit in the bind pose; a root offset of the poses (bone 0's o) is taken out again
    const o = body.skel[0].o;
    const to = o ? new THREE.Matrix4().makeTranslation(o[0], o[1], o[2]) : null;
    const back = o ? new THREE.Matrix4().makeTranslation(-o[0], -o[1], -o[2]) : null;
    return boneWorld(body.skel, stand ? 's' : 'd', bodyType).map((m, i) => {
      m.multiply(inv[i]);
      return o ? back.clone().multiply(m).multiply(to) : m;
    });
  }
  // face slider of a part bone, in the bone's own axes around its pivot (strengths are a guess)
  function sliderMat(bone, list) {
    const sc = new THREE.Vector3(1, 1, 1), rot = new THREE.Euler(), mv = new THREE.Vector3();
    let any = false;
    for (const [id, kind, axis, factor, pid] of list) {
      if (id !== bone[1]) continue;
      const v = (+face?.[pid] || 0) * factor;
      if (!v) continue;
      any = true;
      const ax = 'xyz'[axis];
      if (kind === 's') sc[ax] *= 1 + 0.3 * v;
      else if (kind === 'r') rot[ax] += THREE.MathUtils.degToRad(20) * v;
      else mv[ax] += 0.02 * v;
    }
    if (!any) return null;
    const [, , px, py, pz, ...e] = bone;
    const A = new THREE.Matrix4().set(e[0], e[3], e[6], 0, e[1], e[4], e[7], 0, e[2], e[5], e[8], 0, 0, 0, 0, 1);
    const S = new THREE.Matrix4().compose(mv, new THREE.Quaternion().setFromEuler(rot), sc);
    return new THREE.Matrix4().makeTranslation(px, py, pz).multiply(A).multiply(S)
      .multiply(A.clone().transpose()).multiply(new THREE.Matrix4().makeTranslation(-px, -py, -pz));
  }
  // per vertex without weights: the body bone (with an id) whose rest position is nearest, else -1
  function rigidBones(g, body) {
    const n = g.pos.length / 3, out = new Int16Array(n).fill(-1);
    const rest = boneWorld(body.skel, 'd', null), o = body.skel[0].o || [0, 0, 0];
    const cand = body.skel.map((b, i) => (b.id != null && i > 0 ? i : -1)).filter((i) => i >= 0)
      .map((i) => [i, rest[i].elements[12] - o[0], rest[i].elements[13] - o[1], rest[i].elements[14] - o[2]]);
    for (let i = 0; i < n; i++) {
      let w = 0;
      for (let k = 0; k < 4; k++) w += g.skin.w[i * 4 + k];
      if (w) continue;
      const x = g.pos[i * 3], y = g.pos[i * 3 + 1], z = g.pos[i * 3 + 2];
      let best = -1, bd = Infinity;
      for (const [j, bx, by, bz] of cand) {
        const dd = (x - bx) ** 2 + (y - by) ** 2 + (z - bz) ** 2;
        if (dd < bd) { bd = dd; best = j; }
      }
      out[i] = best;
    }
    return out;
  }

  function applyPose() {
    const d = doc;
    if (!d || !current.length || !d.body.skel) return;
    const B = bodySkin(d.body);
    const v = new THREE.Vector3(), acc = new THREE.Vector3();
    for (const c of current) {
      const { g, meta, geo } = c;
      if (!g.skin) continue;
      const mats = c.body ? B : meta.bones.map((bn) => {
        const sm = sliderMat(bn, d.sliders || []);
        return sm ? B[bn[0]].clone().multiply(sm) : B[bn[0]];
      });
      // vertices without weights (some shoulder pieces carry none) follow the nearest body bone
      if (!g.rigid) g.rigid = rigidBones(g, d.body);
      const out = geo.attributes.position.array, src = g.pos, sb = g.skin.b, sw = g.skin.w, rig = g.rigid;
      for (let i = 0, n = src.length / 3; i < n; i++) {
        acc.set(0, 0, 0);
        let wsum = 0;
        for (let k = 0; k < 4; k++) {
          const w = sw[i * 4 + k];
          if (!w) continue;
          const m = mats[sb[i * 4 + k]];
          if (!m) continue;
          v.set(src[i * 3], src[i * 3 + 1], src[i * 3 + 2]).applyMatrix4(m);
          acc.addScaledVector(v, w); wsum += w;
        }
        if (wsum) acc.multiplyScalar(1 / wsum);
        else if (rig[i] >= 0) acc.set(src[i * 3], src[i * 3 + 1], src[i * 3 + 2]).applyMatrix4(B[rig[i]]);
        else acc.set(src[i * 3], src[i * 3 + 1], src[i * 3 + 2]);
        out[i * 3] = acc.x; out[i * 3 + 1] = acc.y; out[i * 3 + 2] = acc.z;
      }
      geo.attributes.position.needsUpdate = true;
      geo.computeVertexNormals();
      geo.computeBoundingBox(); geo.computeBoundingSphere();
    }
    placeWeapon();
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
    status = tx('Lädt Modell …', 'Loading model …', 'Chargement du modèle …');
    const d = await getDoc(race, gender);
    if (my !== token) return;
    if (!d) { missing = true; status = ''; return; }
    missing = false;
    const sel = {};
    for (const [k, v] of Object.entries(labels || {})) sel[+k] = v;
    const looks = pick(d, sel);
    // creation outfit of the chosen class and gear set (CharacterCreationArmorSet)
    let armor, P = d.parts;
    if (items) {
      // equipped items: their ItemDisplay from the gear file
      const g = await getGear(race, gender);
      if (my !== token) return;
      const map = g ? await itemDisp : {};
      armor = g ? [...new Set(items.map((id) => map[id]?.[0]).filter(Boolean))].map((id) => ({ slot: 'armor', id, e: g.displays[id] })).filter((x) => x.e) : [];
      if (g) {
        P = { ...d.parts, ...g.parts };
        // underwear where legs or chest are empty (skin layers, like the game)
        const has = new Set(items.map((id) => map[id]?.[1]));
        for (const [slot, id] of Object.entries(g.naked || {})) if (!has.has(slot) && g.displays[id]) looks.push({ slot: 'under', id, e: g.displays[id] });
      }
    } else {
      const armorIds = (outfit && d.armor?.[outfit[0]]?.[outfit[1]]) || [];
      armor = armorIds.map((id) => ({ slot: 'armor', id, e: d.displays[id] })).filter((x) => x.e);
    }
    const chosen = [...looks, ...armor];
    bodyType = chosen.find((c) => c.e.pose)?.e.pose || null;
    const meshes = new Set(chosen.flatMap((c) => c.e.mesh || []));
    // the body's own ears or horns (body parts 11/12 ears, 96 Draken horns) give way to the
    // ear/horn model of slot 27, which carries the same body part ids
    // armor models likewise replace the body pieces they carry (torso, arms, legs, ...)
    const hideParts = new Set(chosen.filter((c) => (c.slot === 27 || c.slot === 'armor') && c.e.m && P[c.e.m])
      .flatMap((c) => P[c.e.m].subs.map((x) => x[3]).filter(Boolean)));
    const parts = [d.body, ...chosen.filter((c) => c.e.m && P[c.e.m]).map((c) => P[c.e.m])];
    const geos = await Promise.all(parts.map(getGeo));
    // skin atlas, layer by layer in slot order
    const order = (s) => { const i = SLOT_ORDER.indexOf(s); return i < 0 ? 99 : i; };
    const layers = chosen.filter((c) => c.e.tex).sort((a, b) => order(a.slot) - order(b.slot));
    const rect = Object.fromEntries(d.layout.map(([id, x0, y0, x1, y1]) => [id, [x0, y0, x1 - x0, y1 - y0]]));
    // a layer with a mask only touches the regions its mask covers
    const imgs = await Promise.all(layers.map((c) => Promise.all(Object.entries(c.e.tex)
      .filter(([reg]) => !c.e.mask || c.e.mask[reg])
      .map(async ([reg, name]) => [reg, await getPiece(name, c.e.mask?.[reg], c.e.dye?.[reg], c.e.ramp)]))));
    // armor atlas (layout 10), pieces by priority, low first
    const arect = Object.fromEntries((d.alayout || []).map(([id, x0, y0, x1, y1]) => [id, [x0, y0, x1 - x0, y1 - y0]]));
    const alayers = armor.filter((c) => c.e.atex).sort((a, b) => (a.e.prio || 0) - (b.e.prio || 0));
    const aimgs = await Promise.all(alayers.map((c) => Promise.all(Object.entries(c.e.atex)
      .map(async ([reg, name]) => [reg, await getPiece(name, c.e.amask?.[reg])]))));
    if (my !== token) return;
    const actx = armorCanvas.getContext('2d');
    actx.fillStyle = '#5d5a55'; actx.fillRect(0, 0, 1024, 1024);
    for (const list of aimgs) for (const [reg, c] of list) if (c && arect[reg]) actx.drawImage(c, ...arect[reg]);
    armorTex.needsUpdate = true;
    const ctx = atlasCanvas.getContext('2d');
    ctx.fillStyle = '#7d7468'; ctx.fillRect(0, 0, 1024, 1024);
    for (const list of imgs) for (const [reg, c] of list) if (c && rect[reg]) ctx.drawImage(c, ...rect[reg]);
    atlasTex.needsUpdate = true;
    // meshes
    while (root.children.length) { const m = root.children.pop(); m.geometry.dispose(); }
    current = [];
    const faceFile = chosen.find((c) => c.slot === 25 && c.e.m)?.e.m;
    let faceGeo = null;
    parts.forEach((meta, i) => {
      const g = geos[i];
      const idx = [], aidx = [];
      for (const [start, count, mesh, part, mat] of meta.subs) {
        // Hat_Hair01-03 (124-126) are hair versions for under a hat: mesh 0 is the hair without one
        // the high bit (0x10000) marks a group's default variant; the low 16 bits are the ModelMesh id
        if (mesh && !meshes.has(mesh & 0xffff)) continue;
        if (i === 0 && hideParts.has(part)) continue;
        // a body piece without texture coordinates (Mordesh: a stand-in head under the face model)
        if (i === 0 && noUv(g, start, count)) continue;
        // a material of an armor model samples either the skin atlas or the armor atlas
        const into = meta.mats?.[mat] === 'a' ? aidx : idx;
        for (let k = start; k < start + count; k++) into.push(g.idx[k]);
      }
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(g.pos), 3));
      geo.setAttribute('uv', new THREE.BufferAttribute(g.uv, 2));
      geo.setIndex([...idx, ...aidx]);
      geo.addGroup(0, idx.length, 0);
      if (aidx.length) geo.addGroup(idx.length, aidx.length, 1);
      geo.computeVertexNormals();
      root.add(new THREE.Mesh(geo, [material, armorMaterial]));
      current.push({ meta, g, geo, body: i === 0 });
      if (meta.file === faceFile) faceGeo = geo;
    });
    applyPose();
    if (faceGeo) { faceGeo.computeBoundingBox(); headBox = faceGeo.boundingBox.clone(); } else headBox = null;
    if (docKey !== bodyBox?.key) {
      const box = new THREE.Box3().setFromObject(root.children[0]);
      bodyBox = { key: docKey, box };
      frame('body');
    }
    placeWeapon();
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
    wroot = new THREE.Group(); scene.add(wroot);
    const floor = new THREE.Mesh(new THREE.CircleGeometry(1.6, 48), new THREE.MeshBasicMaterial({ color: 0x22d3c5, transparent: true, opacity: 0.08 }));
    floor.rotation.x = -Math.PI / 2; scene.add(floor);
    atlasCanvas = document.createElement('canvas'); atlasCanvas.width = atlasCanvas.height = 1024;
    atlasTex = new THREE.CanvasTexture(atlasCanvas);
    atlasTex.flipY = false; atlasTex.colorSpace = THREE.SRGBColorSpace; atlasTex.anisotropy = 4;
    material = new THREE.MeshStandardMaterial({ map: atlasTex, roughness: 0.75, metalness: 0, side: THREE.DoubleSide });
    armorCanvas = document.createElement('canvas'); armorCanvas.width = armorCanvas.height = 1024;
    armorTex = new THREE.CanvasTexture(armorCanvas);
    armorTex.flipY = false; armorTex.colorSpace = THREE.SRGBColorSpace; armorTex.anisotropy = 4;
    armorMaterial = new THREE.MeshStandardMaterial({ map: armorTex, roughness: 0.6, metalness: 0.1, side: THREE.DoubleSide });
    const resize = () => {
      const w = host.clientWidth, h = host.clientHeight;
      renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
    };
    const ro = new ResizeObserver(resize); ro.observe(host); resize();
    renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); });
    update();
    return () => { ro.disconnect(); renderer.setAnimationLoop(null); renderer.dispose(); controls.dispose(); };
  });

  $effect(() => { race; gender; JSON.stringify(labels); JSON.stringify(outfit); JSON.stringify(items); if (renderer) update(); });
  $effect(() => { stand; JSON.stringify(face); if (renderer) applyPose(); });
  $effect(() => { weapon?.id; weapon?.l; race; gender; if (renderer) showWeapon(); });
</script>

<div class="view" class:compact>
  <div class="canvas" bind:this={host}></div>
  {#if status}<div class="status">{status}</div>{/if}
  {#if missing}
    <div class="missing">{tx('Für diese Kombination gibt es noch keine Modelldaten. Baue die Daten mit build_all.py neu.', 'No model data for this combination yet. Rebuild the data with build_all.py.', 'Pas encore de données de modèle pour cette combinaison. Reconstruis les données avec build_all.py.')}</div>
  {/if}
  {#if !compact}
  <div class="cams">
    <button onclick={() => frame('body')}>{tx('Körper', 'Body', 'Corps')}</button>
    <button onclick={() => frame('face')}>{tx('Gesicht', 'Face', 'Visage')}</button>
  </div>
  <div class="poses">
    <button class:on={stand} onclick={() => (stand = true)}>{tx('Stehen', 'Stand', 'Debout')}</button>
    <button class:on={!stand} onclick={() => (stand = false)}>{tx('Grundpose', 'Base pose', 'Pose de base')}</button>
  </div>
  <p class="hint">{tx('Ziehen dreht, Mausrad zoomt, Rechtsklick verschiebt.', 'Drag to rotate, wheel to zoom, right-drag to pan.', 'Glisser pour tourner, molette pour zoomer, clic droit pour déplacer.')}</p>
  {/if}
</div>

<style>
  .view { position: relative; }
  .canvas { width: 100%; aspect-ratio: 4 / 5; border-radius: var(--r); overflow: hidden;
    background: radial-gradient(ellipse at 50% 35%, color-mix(in srgb, var(--accent) 14%, var(--surface-2)), var(--bg) 75%); }
  .canvas :global(canvas) { width: 100%; height: 100%; display: block; cursor: grab; }
  .status, .missing { position: absolute; left: 50%; top: 45%; transform: translate(-50%, -50%); color: var(--muted); font-size: .9rem; text-align: center; max-width: 80%; }
  .cams { position: absolute; top: .6rem; right: .6rem; display: flex; gap: .35rem; }
  .cams button { border: 1px solid var(--line); background: color-mix(in srgb, var(--bg) 75%, transparent); color: var(--text-2); border-radius: 3px; padding: .3rem .65rem; cursor: pointer; font-size: .82rem; backdrop-filter: blur(6px); }
  .cams button:hover, .poses button:hover { color: var(--accent); border-color: var(--accent); }
  .poses { position: absolute; top: .6rem; left: .6rem; display: flex; gap: .35rem; }
  .poses button { border: 1px solid var(--line); background: color-mix(in srgb, var(--bg) 75%, transparent); color: var(--text-2); border-radius: 3px; padding: .3rem .65rem; cursor: pointer; font-size: .82rem; backdrop-filter: blur(6px); }
  .poses button.on { color: var(--accent); border-color: var(--accent); }
  .compact .canvas { aspect-ratio: 3 / 4; background: none; }
  .hint { margin: .5rem 0 0; color: var(--muted); font-size: .78rem; }
</style>
