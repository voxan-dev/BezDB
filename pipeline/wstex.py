"""Decode WildStar .tex textures into PIL images.

Formats seen in the client:
  * 0/1 uncompressed BGRA, 6 one 8-bit channel,
  * 13/14/15 DXT1/DXT3/DXT5,
  * format 0 with the "compressed" flag: a JPEG-like codec. Per 16x16 macroblock it stores
    4 luma blocks, 1 Co block, 1 Cg block (4:2:0) and 4 alpha blocks, Huffman-coded with the
    standard JPEG (Annex K) tables, MSB-first, no byte stuffing, DC predicted per layer.
    Quantisation is the standard JPEG table scaled by the per-layer quality in the header.
    Colour is YCoCg. Compression type 2 uses 8x8 macroblocks without subsampling, type 1
    four plain layers (normal maps); see _decode_jpeg.

Header (112 bytes): 'XFG\\0', version, width, height, depth, sides, mip count, format,
compressed flag, compression type, 4x (quality, has default, default value), mip size count,
13 mip sizes, unknown. Mips follow smallest first.
"""
import io
import struct

import numpy as np
from PIL import Image

_DC_L = ([0, 1, 5, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0], bytes(range(12)))
_DC_C = ([0, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0], bytes(range(12)))
_AC_L = ([0, 2, 1, 3, 3, 2, 4, 3, 5, 5, 4, 4, 0, 0, 1, 0x7d], bytes.fromhex(
    "01020300041105122131410613516107227114328191a1082342b1c11552d1f02433627282090a161718191a25262728292a3435363738393a43444546"
    "4748494a535455565758595a636465666768696a737475767778797a838485868788898a92939495969798999aa2a3a4a5a6a7a8a9aab2b3b4b5b6b7b8"
    "b9bac2c3c4c5c6c7c8c9cad2d3d4d5d6d7d8d9dae1e2e3e4e5e6e7e8e9eaf1f2f3f4f5f6f7f8f9fa"))
_AC_C = ([0, 2, 1, 2, 4, 4, 3, 4, 7, 5, 4, 4, 0, 1, 2, 0x77], bytes.fromhex(
    "000102031104052131061241510761711322328108144291a1b1c109233352f0156272d10a162434e125f11718191a262728292a35363738393a434445"
    "464748494a535455565758595a636465666768696a737475767778797a82838485868788898a92939495969798999aa2a3a4a5a6a7a8a9aab2b3b4b5b6"
    "b7b8b9bac2c3c4c5c6c7c8c9cad2d3d4d5d6d7d8d9dae2e3e4e5e6e7e8e9eaf2f3f4f5f6f7f8f9fa"))


def _table(spec):
    bits, vals = spec
    t, code, k = {}, 0, 0
    for length in range(1, 17):
        for _ in range(bits[length - 1]):
            t[(length, code)] = vals[k]
            k += 1
            code += 1
        code <<= 1
    return t


DCL, DCC, ACL, ACC = map(_table, (_DC_L, _DC_C, _AC_L, _AC_C))
ZIGZAG = [0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21, 28,
          35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63]
Q_LUMA = [16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55, 14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22, 29, 51, 87, 80, 62,
          18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92, 49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99]
Q_CHROMA = [17, 18, 24, 47, 99, 99, 99, 99, 18, 21, 26, 66, 99, 99, 99, 99, 24, 26, 56, 99, 99, 99, 99, 99, 47, 66, 99, 99, 99, 99, 99, 99] + [99] * 32
_C = np.array([[(np.sqrt(.5) if u == 0 else 1) * np.cos((2 * x + 1) * u * np.pi / 16) for x in range(8)] for u in range(8)]) / 2


class TexError(Exception):
    pass


class _Bits:
    def __init__(self, data):
        self.v = int.from_bytes(data, 'big') if data else 0
        self.n = len(data) * 8
        self.p = 0

    def get(self, k):
        if k == 0:
            return 0
        if self.p + k > self.n:
            raise TexError('out of data')
        self.p += k
        return (self.v >> (self.n - self.p)) & ((1 << k) - 1)

    def huff(self, t):
        code = 0
        for length in range(1, 17):
            code = (code << 1) | self.get(1)
            s = t.get((length, code))
            if s is not None:
                return s
        raise TexError('bad huffman code')


def _ext(v, n):
    return v if n == 0 or v >= (1 << (n - 1)) else v - (1 << n) + 1


def _block(br, dct, act):
    n = br.huff(dct)
    co = [0] * 64
    co[0] = _ext(br.get(n), n)
    k = 1
    while k < 64:
        rs = br.huff(act)
        r, s = rs >> 4, rs & 15
        if s == 0:
            if r == 15:
                k += 16
                continue
            break
        k += r
        if k > 63:
            raise TexError('coefficient index out of range')
        co[k] = _ext(br.get(s), s)
        k += 1
    return co


def _qt(base, q):
    q = max(1, min(100, q))
    s = 5000 // q if q < 50 else 200 - 2 * q
    return np.array([min(255, max(1, (b * s + 50) // 100)) for b in base], float).reshape(8, 8)


def _decode_jpeg(data, w, h, hdr, ctype):
    """hdr: 4x (quality, has default, default). ctype 0: 16x16 macroblocks, 4 Y + Co + Cg (4:2:0) + 4 A;
    ctype 2: 8x8, one block each of Y, Co, Cg, A; ctype 1: 8x8, four plain layers (luma tables,
    used for normal maps). A layer with a default value is not stored."""
    quals, defs, dval = hdr[0::3], hdr[1::3], hdr[2::3]
    br = _Bits(data)
    m = 16 if ctype == 0 else 8
    mw, mh = (w + m - 1) // m, (h + m - 1) // m
    sub = (1, 2, 2, 1) if ctype == 0 else (1, 1, 1, 1)
    chroma = (False, True, True, False) if ctype in (0, 2) else (False,) * 4
    planes = [np.full((mh * m // sub[i], mw * m // sub[i]), float(dval[i])) for i in range(4)]
    qts = [_qt(Q_CHROMA if chroma[i] else Q_LUMA, quals[i]) for i in range(4)]
    tabs = [(DCC, ACC) if chroma[i] else (DCL, ACL) for i in range(4)]
    pred = [0, 0, 0, 0]
    for my in range(mh):
        for mx in range(mw):
            for li in range(4):
                if defs[li]:
                    continue
                side = m // sub[li]
                per = side // 8
                for b in range(per * per):
                    co = _block(br, *tabs[li])
                    pred[li] += co[0]
                    co[0] = pred[li]
                    f = np.zeros(64)
                    f[ZIGZAG] = co
                    px = _C.T @ (f.reshape(8, 8) * qts[li]) @ _C + 128
                    y0, x0 = my * side + (b // per) * 8, mx * side + (b % per) * 8
                    planes[li][y0:y0 + 8, x0:x0 + 8] = px
    if ctype == 1:
        img = np.stack(planes, -1)[:h, :w]
    else:
        y, a = planes[0], planes[3]
        k = np.ones((sub[1], sub[1]))
        # chroma is stored YCoCg-R style (twice the range): halve it
        co = (np.kron(planes[1], k) - 128) / 2
        cg = (np.kron(planes[2], k) - 128) / 2
        t = y - cg
        img = np.stack([t + co, y + cg, t - co, a], -1)[:h, :w]
    return Image.fromarray(np.clip(np.rint(img), 0, 255).astype(np.uint8), 'RGBA')


def load(data):
    """The largest mip of a .tex file as an RGBA PIL image."""
    if len(data) < 112 or data[:4] != b'XFG\x00':
        raise TexError('not a texture')
    _, _ver, w, h, _depth, _sides, mips, fmt, compressed, ctype = struct.unpack_from('<4s9I', data, 0)
    sizes = struct.unpack_from('<13I', data, 56)[:mips]
    if fmt == 0 and compressed:
        off = 112 + sum(sizes[:-1])
        return _decode_jpeg(data[off:off + sizes[-1]], w, h, data[40:52], ctype)
    if fmt in (0, 1):
        n = w * h * 4
        return Image.frombytes('RGBA', (w, h), data[len(data) - n:], 'raw', 'BGRA')
    if fmt == 6:  # 8-bit, one channel (blend masks)
        n = w * h
        return Image.frombytes('L', (w, h), data[len(data) - n:]).convert('RGBA')
    if fmt in (13, 14, 15):
        four = {13: b'DXT1', 14: b'DXT3', 15: b'DXT5'}[fmt]
        bs = 8 if fmt == 13 else 16
        n = ((w + 3) // 4) * ((h + 3) // 4) * bs
        dds = (b'DDS ' + struct.pack('<7I', 124, 0x1007, h, w, 0, 0, 0) + b'\0' * 44 + struct.pack('<2I', 32, 4) + four
               + b'\0' * 20 + struct.pack('<I', 0x1000) + b'\0' * 16)
        return Image.open(io.BytesIO(dds + data[len(data) - n:])).convert('RGBA')
    raise TexError('unsupported texture format %d' % fmt)
