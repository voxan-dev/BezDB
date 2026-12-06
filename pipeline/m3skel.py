"""Skeleton and poses of WildStar M3 models (for the customizer preview).

Bones: +0x180/+0x188 in the M3 header, 0x160 bytes each: +0x00 id (int16, ModelBone id or -1),
+0x04 parent (int16), +0x10 eight animation tracks of 24 bytes (u32 key count, -, u64 times, u64
values; offsets count from the end of the bone array), +0xd0 bind matrix (column-major, model
space), +0x110 its inverse. Tracks: 0 scale (3 half floats), 1 body-type scale, 2/3 the parent's
(compensation, unused here), 4 rotation (4 int16 / 16384, x y z w), 5 body-type rotation,
6 translation (3 floats, parent space), 7 body-type translation. Scale does not pass to child bones.
A bone whose bind matrix is mirrored relative to its parent (determinant < 0) gets the negated
rotation. Times: Default_BasePose (sequence 210) and Default_Stand (150) from the sequence table
(+0x10/+0x18, 0x70 bytes: id u16, start u32 at +0x0c); the body types A-F are keyed at
1000, 1333, 1667, 2000, 2333 and 2667 in the body-type tracks, neutral at 50000.
"""
import bisect
import struct

import numpy as np

H = 0x630
BODY_TYPE_TIMES = (1000, 1333, 1667, 2000, 2333, 2667)
NEUTRAL = 50000


def _q(d, o):
    return struct.unpack_from('<Q', d, o)[0]


def bones(d):
    n, off = _q(d, 0x180), _q(d, 0x188)
    base, end = H + off, H + off + n * 0x160
    out = []
    for i in range(n):
        o = base + i * 0x160
        gid, _flags, par = struct.unpack_from('<hHh', d, o)
        bind = np.array(struct.unpack_from('<16f', d, o + 0xd0)).reshape(4, 4).T
        tracks = []
        for t in range(8):
            c = struct.unpack_from('<I', d, o + 0x10 + t * 24)[0]
            tracks.append((c, end + _q(d, o + 0x18 + t * 24), end + _q(d, o + 0x20 + t * 24)))
        out.append({'gid': gid, 'par': par, 'bind': bind, 'tracks': tracks})
    return out


def sequences(d):
    seqs = {}
    for i in range(_q(d, 0x10)):
        o = H + _q(d, 0x18) + i * 0x70
        sid = struct.unpack_from('<H', d, o)[0]
        seqs.setdefault(sid, struct.unpack_from('<2I', d, o + 0x0c))
    return seqs


_FMT = {0: (6, '<3e', 1), 1: (6, '<3e', 1), 4: (8, '<4h', 1 / 16384), 5: (8, '<4h', 1 / 16384), 6: (12, '<3f', 1), 7: (12, '<3f', 1)}


def key(d, b, track, t, end=None):
    """Value of a track at time t. Keys are sparse: a bone that does not change within a sequence
    may have its first key there at the sequence's end, so with `end` the first key in [t, end] wins."""
    c, ts, vo = b['tracks'][track]
    if not c:
        return None
    times = struct.unpack_from('<%dI' % c, d, ts)
    i = bisect.bisect_left(times, t)
    if end is None or i >= c or times[i] > end:
        i = max(0, bisect.bisect_right(times, t) - 1)
    sz, fmt, sc = _FMT[track]
    return np.array(struct.unpack_from(fmt, d, vo + i * sz), float) * sc


def quat_mat(q):
    x, y, z, w = q / (np.linalg.norm(q) or 1)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def local(d, bs, i, t, end=None):
    """(3x4 local matrix passed to children, own scale) of bone i at time t."""
    b = bs[i]
    pb = bs[b['par']]['bind'] if b['par'] >= 0 else np.eye(4)
    lb = np.linalg.inv(pb) @ b['bind']
    s, r, tr = key(d, b, 0, t, end), key(d, b, 4, t, end), key(d, b, 6, t, end)
    if s is None and r is None and tr is None:
        return lb[:3, :], np.ones(3)
    m = np.eye(4)
    if r is not None:
        rot = quat_mat(r)
        if np.linalg.det(lb[:3, :3]) < 0:
            rot = -rot
    else:
        rot = lb[:3, :3] / (np.linalg.norm(lb[:3, 0]) or 1)
    m[:3, :3] = rot
    m[:3, 3] = tr if tr is not None else lb[:3, 3]
    return m[:3, :], (s if s is not None else np.ones(3))


def body_types(d, b):
    """Per body type A-F: (scale factor xyz, translation offset xyz) or None when neutral."""
    out = []
    ns, nt = key(d, b, 1, NEUTRAL), key(d, b, 7, NEUTRAL)
    for t in BODY_TYPE_TIMES:
        s, tr = key(d, b, 1, t), key(d, b, 7, t)
        f = s / ns if s is not None and ns is not None and np.all(ns) else np.ones(3)
        o = tr - nt if tr is not None and nt is not None else np.zeros(3)
        out.append(None if np.allclose(f, 1, atol=1e-3) and np.allclose(o, 0, atol=1e-4) else [round(float(v), 4) for v in (*f, *o)])
    return out


def skeleton(d):
    """JSON-ready skeleton of a body model: per bone parent, id, default and stand poses, body types."""
    bs = bones(d)
    seqs = sequences(d)
    t_def = seqs.get(210, (33333, 33333))
    t_stand = seqs.get(150, t_def)
    # some models (Mordesh) key their root with an offset that the bind pose (and so the vertices)
    # lacks: the default pose's world matrices are the bind matrices moved by this; bone 0 carries it
    world = []
    for i, b in enumerate(bs):
        m, _ = local(d, bs, i, *t_def)
        m4 = np.eye(4)
        m4[:3, :] = m
        world.append(world[b['par']] @ m4 if b['par'] >= 0 else m4)
    off = np.median([w[:3, 3] - b['bind'][:3, 3] for w, b in zip(world, bs)], axis=0)
    out = []
    for i, b in enumerate(bs):
        e = {'p': b['par']}
        if i == 0 and np.linalg.norm(off) > 1e-3:
            e['o'] = [round(float(v), 5) for v in off]
        if b['gid'] >= 0:
            e['id'] = b['gid']
        for name, t in (('d', t_def), ('s', t_stand)):
            m, s = local(d, bs, i, *t)
            e[name] = [round(float(v), 5) for v in (*m.T.reshape(-1), *s)]  # column-major 3x4, then scale
        bt = body_types(d, b)
        if any(bt):
            e['bt'] = bt
        out.append(e)
    return out


def body_ids(d):
    """(ModelBone id -> bone index, bind matrices) of a body model."""
    bs = bones(d)
    return {b['gid']: i for i, b in enumerate(bs) if b['gid'] >= 0}, [b['bind'] for b in bs]


def part_bones(d, body):
    """Per bone of a part (face, hair, horns, tail): [body bone it follows, ModelBone id or -1, pivot
    xyz, unit axes x y z]. A bone follows the body bone with its id, else the body bone with the same
    bind matrix (bones without an id, e.g. forearms or tail bones), else its nearest ancestor that does."""
    ids, binds = body
    bpos = np.array([b[:3, 3] for b in binds])
    bs = bones(d)

    def match(b):
        if b['gid'] in ids:
            return ids[b['gid']]
        if np.linalg.norm(b['bind'][:3, 3]) < 1e-3:  # helper bones at the origin match nothing
            return None
        dist = np.linalg.norm(bpos - b['bind'][:3, 3], axis=1)
        for k in np.argsort(dist)[:4]:
            if dist[k] < 1e-3 and np.allclose(binds[k][:3, :3], b['bind'][:3, :3], atol=1e-3):
                return int(k)
        return None

    out = []
    for b in bs:
        j, k = b, None
        while j is not None:
            k = match(j)
            if k is not None:
                break
            j = bs[j['par']] if j['par'] >= 0 else None
        m = b['bind']
        axes = [m[:3, c] / (np.linalg.norm(m[:3, c]) or 1) for c in range(3)]
        out.append([k if k is not None else 0, int(b['gid'])] + [round(float(v), 4) for v in (*m[:3, 3], *np.concatenate(axes))])
    return out
