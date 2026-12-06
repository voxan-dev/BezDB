// WildStar "Character Customization Code": base64 of a zlib stream holding little-endian u32s.
//
// Layout as read from codes made by the game (version 2):
//   0xF00D, version, race, gender (0 male, 1 female), faction (166 Dominion, 167 Exile),
//   label count, slider count, then label count pairs (label id, value),
//   then slider count float32 values (face sliders; assumed, not yet seen in a sample).

const MAGIC = 0xf00d;

async function inflate(bytes) {
  const s = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate'));
  return new Uint8Array(await new Response(s).arrayBuffer());
}

async function deflate(bytes) {
  const s = new Blob([bytes]).stream().pipeThrough(new CompressionStream('deflate'));
  return new Uint8Array(await new Response(s).arrayBuffer());
}

export async function decode(code) {
  const clean = code.trim().replace(/\s+/g, '');
  let raw;
  try {
    raw = Uint8Array.from(atob(clean), (c) => c.charCodeAt(0));
  } catch {
    throw new Error('base64');
  }
  const bytes = await inflate(raw).catch(() => { throw new Error('zlib'); });
  const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const u = (i) => dv.getUint32(i * 4, true);
  const words = bytes.byteLength / 4;
  if (words < 7 || u(0) !== MAGIC) throw new Error('magic');
  const out = { version: u(1), race: u(2), gender: u(3), faction: u(4), labels: {}, sliders: [], raw: [] };
  const nLabels = u(5), nSliders = u(6);
  let i = 7;
  for (let k = 0; k < nLabels && i + 1 < words; k++, i += 2) out.labels[u(i)] = u(i + 1);
  for (let k = 0; k < nSliders && i < words; k++, i++) out.sliders.push(dv.getFloat32(i * 4, true));
  for (let k = 0; k < words; k++) out.raw.push(u(k));
  out.extra = words - i; // words we could not place
  return out;
}

export async function encode({ version = 2, race, gender, faction, labels, sliders = [] }) {
  const entries = Object.entries(labels).map(([k, v]) => [Number(k), Number(v)]).sort((a, b) => a[0] - b[0]);
  const words = 7 + entries.length * 2 + sliders.length;
  const dv = new DataView(new ArrayBuffer(words * 4));
  [MAGIC, version, race, gender, faction, entries.length, sliders.length].forEach((v, i) => dv.setUint32(i * 4, v, true));
  let i = 7;
  for (const [k, v] of entries) { dv.setUint32(i * 4, k, true); dv.setUint32(i * 4 + 4, v, true); i += 2; }
  for (const f of sliders) { dv.setFloat32(i * 4, f, true); i++; }
  const z = await deflate(new Uint8Array(dv.buffer));
  let s = '';
  for (const b of z) s += String.fromCharCode(b);
  return btoa(s);
}
