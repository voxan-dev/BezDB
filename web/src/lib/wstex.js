// WildStar .tex decoder for the browser (same formats as pipeline/wstex.py).
// Returns {width, height, data: Uint8ClampedArray RGBA} for the largest mip.

const spec = (bits, hex) => ({ bits, vals: hex.match(/../g).map((h) => parseInt(h, 16)) });
const DC_L = spec([0, 1, 5, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0], '000102030405060708090a0b');
const DC_C = spec([0, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0], '000102030405060708090a0b');
const AC_L = spec([0, 2, 1, 3, 3, 2, 4, 3, 5, 5, 4, 4, 0, 0, 1, 0x7d],
  '01020300041105122131410613516107227114328191a1082342b1c11552d1f02433627282090a161718191a25262728292a3435363738393a43444546' +
  '4748494a535455565758595a636465666768696a737475767778797a838485868788898a92939495969798999aa2a3a4a5a6a7a8a9aab2b3b4b5b6b7b8' +
  'b9bac2c3c4c5c6c7c8c9cad2d3d4d5d6d7d8d9dae1e2e3e4e5e6e7e8e9eaf1f2f3f4f5f6f7f8f9fa');
const AC_C = spec([0, 2, 1, 2, 4, 4, 3, 4, 7, 5, 4, 4, 0, 1, 2, 0x77],
  '000102031104052131061241510761711322328108144291a1b1c109233352f0156272d10a162434e125f11718191a262728292a35363738393a434445' +
  '464748494a535455565758595a636465666768696a737475767778797a82838485868788898a92939495969798999aa2a3a4a5a6a7a8a9aab2b3b4b5b6' +
  'b7b8b9bac2c3c4c5c6c7c8c9cad2d3d4d5d6d7d8d9dae2e3e4e5e6e7e8e9eaf2f3f4f5f6f7f8f9fa');

// canonical Huffman: per length the first code, the count and the index of its first symbol
function table({ bits, vals }) {
  const first = new Int32Array(17), count = new Int32Array(17), start = new Int32Array(17);
  let code = 0, k = 0;
  for (let len = 1; len <= 16; len++) {
    first[len] = code; count[len] = bits[len - 1]; start[len] = k;
    code = (code + bits[len - 1]) << 1; k += bits[len - 1];
  }
  return { first, count, start, vals };
}
const DCL = table(DC_L), DCC = table(DC_C), ACL = table(AC_L), ACC = table(AC_C);
const ZIGZAG = [0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21, 28,
  35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63];
const Q_LUMA = [16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55, 14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22, 29, 51, 87, 80, 62,
  18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92, 49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99];
const Q_CHROMA = [17, 18, 24, 47, 99, 99, 99, 99, 18, 21, 26, 66, 99, 99, 99, 99, 24, 26, 56, 99, 99, 99, 99, 99, 47, 66, 99, 99, 99, 99, 99, 99]
  .concat(new Array(32).fill(99));
const COS = new Float64Array(64);
for (let u = 0; u < 8; u++) for (let x = 0; x < 8; x++) COS[u * 8 + x] = (u === 0 ? Math.SQRT1_2 : 1) * Math.cos(((2 * x + 1) * u * Math.PI) / 16) / 2;

function qt(base, q) {
  q = Math.max(1, Math.min(100, q));
  const s = q < 50 ? Math.floor(5000 / q) : 200 - 2 * q;
  return base.map((b) => Math.min(255, Math.max(1, Math.floor((b * s + 50) / 100))));
}

class Bits {
  constructor(u8) { this.d = u8; this.p = 0; this.n = u8.length * 8; }
  bit() {
    if (this.p >= this.n) throw new Error('out of data');
    const b = (this.d[this.p >> 3] >> (7 - (this.p & 7))) & 1;
    this.p++;
    return b;
  }
  get(k) { let v = 0; for (let i = 0; i < k; i++) v = (v << 1) | this.bit(); return v; }
  huff(t) {
    let code = 0;
    for (let len = 1; len <= 16; len++) {
      code = (code << 1) | this.bit();
      const i = code - t.first[len];
      if (i >= 0 && i < t.count[len]) return t.vals[t.start[len] + i];
    }
    throw new Error('bad huffman code');
  }
}
const ext = (v, n) => (n === 0 || v >= 1 << (n - 1) ? v : v - (1 << n) + 1);

const co = new Float64Array(64), tmp = new Float64Array(64);
function block(br, dct, act, q, pred, li, out, stride, x0, y0) {
  co.fill(0);
  const n = br.huff(dct);
  pred[li] += ext(br.get(n), n);
  co[0] = pred[li] * q[0];
  for (let k = 1; k < 64;) {
    const rs = br.huff(act), r = rs >> 4, s = rs & 15;
    if (s === 0) { if (r === 15) { k += 16; continue; } break; }
    k += r;
    if (k > 63) throw new Error('coefficient index out of range');
    co[ZIGZAG[k]] = ext(br.get(s), s) * q[ZIGZAG[k]];
    k++;
  }
  // px = C^T * F * C
  for (let u = 0; u < 8; u++) for (let x = 0; x < 8; x++) {
    let s = 0; for (let v = 0; v < 8; v++) s += co[u * 8 + v] * COS[v * 8 + x]; tmp[u * 8 + x] = s;
  }
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
    let s = 0; for (let u = 0; u < 8; u++) s += COS[u * 8 + y] * tmp[u * 8 + x];
    out[(y0 + y) * stride + x0 + x] = s + 128;
  }
}

function decodeJpeg(u8, w, h, hdr, ctype) {
  const br = new Bits(u8);
  const m = ctype === 0 ? 16 : 8;
  const mw = Math.ceil(w / m), mh = Math.ceil(h / m);
  const sub = ctype === 0 ? [1, 2, 2, 1] : [1, 1, 1, 1];
  const chroma = ctype === 1 ? [false, false, false, false] : [false, true, true, false];
  const planes = [], strides = [], qs = [], tabs = [];
  for (let i = 0; i < 4; i++) {
    strides[i] = (mw * m) / sub[i];
    planes[i] = new Float32Array(strides[i] * ((mh * m) / sub[i])).fill(hdr[i * 3 + 2]);
    qs[i] = qt(chroma[i] ? Q_CHROMA : Q_LUMA, hdr[i * 3]);
    tabs[i] = chroma[i] ? [DCC, ACC] : [DCL, ACL];
  }
  const pred = [0, 0, 0, 0];
  for (let my = 0; my < mh; my++) for (let mx = 0; mx < mw; mx++) {
    for (let li = 0; li < 4; li++) {
      if (hdr[li * 3 + 1]) continue;
      const side = m / sub[li], per = side / 8;
      for (let b = 0; b < per * per; b++) {
        block(br, tabs[li][0], tabs[li][1], qs[li], pred, li, planes[li], strides[li], mx * side + (b % per) * 8, my * side + Math.floor(b / per) * 8);
      }
    }
  }
  const out = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const o = (y * w + x) * 4, p0 = y * strides[0] + x, a = planes[3][y * strides[3] + x];
    if (ctype === 1) {
      out[o] = planes[0][p0]; out[o + 1] = planes[1][y * strides[1] + x]; out[o + 2] = planes[2][y * strides[2] + x]; out[o + 3] = a;
    } else {
      const s = sub[1], ci = Math.floor(y / s) * strides[1] + Math.floor(x / s);
      // chroma is stored YCoCg-R style (twice the range): halve it
      const Y = planes[0][p0], Co = (planes[1][ci] - 128) / 2, Cg = (planes[2][ci] - 128) / 2, t = Y - Cg;
      out[o] = t + Co; out[o + 1] = Y + Cg; out[o + 2] = t - Co; out[o + 3] = a;
    }
  }
  return out;
}

function rgb565(v) { return [((v >> 11) & 31) * 255 / 31, ((v >> 5) & 63) * 255 / 63, (v & 31) * 255 / 31]; }
function decodeDxt(u8, w, h, dxt5) {
  const out = new Uint8ClampedArray(w * h * 4), bw = Math.ceil(w / 4), bh = Math.ceil(h / 4), bs = dxt5 ? 16 : 8;
  const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
  for (let by = 0; by < bh; by++) for (let bx = 0; bx < bw; bx++) {
    let o = (by * bw + bx) * bs;
    const alpha = new Array(16).fill(255);
    if (dxt5) {
      const a0 = u8[o], a1 = u8[o + 1], av = [a0, a1];
      if (a0 > a1) for (let i = 1; i < 7; i++) av.push(((7 - i) * a0 + i * a1) / 7);
      else { for (let i = 1; i < 5; i++) av.push(((5 - i) * a0 + i * a1) / 5); av.push(0, 255); }
      let bits = 0n;
      for (let i = 0; i < 6; i++) bits |= BigInt(u8[o + 2 + i]) << BigInt(8 * i);
      for (let i = 0; i < 16; i++) alpha[i] = av[Number((bits >> BigInt(3 * i)) & 7n)];
      o += 8;
    }
    const c0 = dv.getUint16(o, true), c1 = dv.getUint16(o + 2, true), idx = dv.getUint32(o + 4, true);
    const a = rgb565(c0), b = rgb565(c1), pal = [a, b];
    if (c0 > c1 || dxt5) { pal.push(a.map((v, i) => (2 * v + b[i]) / 3), a.map((v, i) => (v + 2 * b[i]) / 3)); }
    else { pal.push(a.map((v, i) => (v + b[i]) / 2), [0, 0, 0]); }
    for (let i = 0; i < 16; i++) {
      const x = bx * 4 + (i & 3), y = by * 4 + (i >> 2);
      if (x >= w || y >= h) continue;
      const c = pal[(idx >> (2 * i)) & 3], p = (y * w + x) * 4;
      out[p] = c[0]; out[p + 1] = c[1]; out[p + 2] = c[2]; out[p + 3] = alpha[i];
    }
  }
  return out;
}

export function decodeTex(buf) {
  const u8 = new Uint8Array(buf), dv = new DataView(buf);
  if (u8[0] !== 0x58 || u8[1] !== 0x46 || u8[2] !== 0x47) throw new Error('not a texture');
  const w = dv.getUint32(8, true), h = dv.getUint32(12, true), mips = dv.getUint32(24, true), fmt = dv.getUint32(28, true);
  const compressed = dv.getUint32(32, true), ctype = dv.getUint32(36, true);
  if (fmt === 0 && compressed) {
    let off = 112;
    for (let i = 0; i < mips - 1; i++) off += dv.getUint32(56 + 4 * i, true);
    const size = dv.getUint32(56 + 4 * (mips - 1), true);
    return { width: w, height: h, data: decodeJpeg(u8.subarray(off, off + size), w, h, u8.subarray(40, 52), ctype) };
  }
  if (fmt === 0 || fmt === 1) {
    const n = w * h * 4, src = u8.subarray(u8.length - n), out = new Uint8ClampedArray(n);
    for (let i = 0; i < n; i += 4) { out[i] = src[i + 2]; out[i + 1] = src[i + 1]; out[i + 2] = src[i]; out[i + 3] = src[i + 3]; }
    return { width: w, height: h, data: out };
  }
  if (fmt === 6) { // 8-bit, one channel (blend masks)
    const n = w * h, src = u8.subarray(u8.length - n), out = new Uint8ClampedArray(n * 4);
    for (let i = 0; i < n; i++) { const v = src[i]; out[i * 4] = out[i * 4 + 1] = out[i * 4 + 2] = out[i * 4 + 3] = v; }
    return { width: w, height: h, data: out };
  }
  if (fmt === 13 || fmt === 15) {
    const n = Math.ceil(w / 4) * Math.ceil(h / 4) * (fmt === 13 ? 8 : 16);
    return { width: w, height: h, data: decodeDxt(u8.subarray(u8.length - n), w, h, fmt === 15) };
  }
  throw new Error('texture format ' + fmt);
}
