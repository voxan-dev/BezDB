#!/usr/bin/env python3
"""Character models for the customizer's 3D preview.

python3 build_models.py --client <unpacked client dir> --client-json <DB-json> --out out/models

<unpacked client dir> must hold Art/Character/** (bezgelor's tools/archive/unpack.py, glob
'Art/Character/**'). For every playable race and sex writes <out>/<race>-<sex>.json and the
geometry of the models it uses (<out>/geo/<name>.bin), and copies the colour textures the
customization options use to <out>/tex/ (the browser decodes them, see web/src/lib/wstex.js).

M3 (models): header 0x630 bytes, offsets relative to its end. +0x200/+0x208 the mesh groups
(u32 ModelMesh ids), +0x250/+0x258 the geometry block:
  +0x18 vertex count (u32), vertex size (u16); +0x20 11 attribute types, +0x2b their offsets
  (type 1 = 3 float, 2 = 3 int16, 5 = 2 half float; attribute 0 = position, 8 = uv);
  +0x68 index count; +0x78 index offset; +0x80/+0x88 submeshes (0x70 bytes: first index,
  first vertex, index count, vertex count, +0x1e group index or 0xffff, +0x22 body part,
  e.g. 96 = a Draken's own horns). Data starts 0xd0
  bytes into the block; indices (u16) count from the submesh's first vertex.
Skin textures: an ItemDisplay's skinColorMap (and skinMaskMap, the layer's blend weights) names a texture that the client keeps cut into
regions, <name>.<ComponentRegion>.tex; the race's ComponentRegionRect layout says where each
region goes in the 1024 x 1024 skin atlas that all of the character's meshes use.
"""
import argparse, hashlib, json, os, shutil, struct, sys
from array import array

H = 0x630
SEX = ('m', 'f')


def table(d, name):
    return list(json.load(open(os.path.join(d, name + '.json'), encoding='utf-8')).values())[0]


def parse_m3(data):
    if data[:4] != b'LDOM':
        raise ValueError('not an M3')
    q = lambda o: struct.unpack_from('<Q', data, o)[0]  # noqa: E731
    groups = list(struct.unpack_from('<%dI' % q(0x200), data, H + q(0x208))) if q(0x200) else []
    if q(0x250) < 1:
        raise ValueError('no geometry')
    g = H + q(0x258)
    nv, stride = struct.unpack_from('<IH', data, g + 0x18)
    types, offs = data[g + 0x20:g + 0x2b], data[g + 0x2b:g + 0x36]
    ni = struct.unpack_from('<I', data, g + 0x68)[0]
    ioff, ns, soff = q(g + 0x78), q(g + 0x80), q(g + 0x88)
    base = g + 0xd0
    pos = array('h')
    if types[0] == 2:
        for i in range(nv):
            pos.extend(struct.unpack_from('<3h', data, base + i * stride + offs[0]))
        scale = 1 / 1024
    elif types[0] == 1:  # floats: store as int16 in 1/1024 units
        for i in range(nv):
            pos.extend(int(max(-32768, min(32767, round(v * 1024)))) for v in struct.unpack_from('<3f', data, base + i * stride + offs[0]))
        scale = 1 / 1024
    else:
        raise ValueError('position type %d' % types[0])
    uv = array('f')
    if types[8] == 5:
        for i in range(nv):
            u, v = struct.unpack_from('<2e', data, base + i * stride + offs[8])
            uv.extend((u, v))
    else:
        uv.extend([0.0] * (nv * 2))
    local = struct.unpack_from('<%dH' % ni, data, base + ioff)
    idx, subs = array('I'), []
    for s in range(ns):
        o = base + soff + s * 0x70
        si, sv, ic, _vc = struct.unpack_from('<4I', data, o)
        grp, _, part = struct.unpack_from('<3H', data, o + 0x1e)
        mesh = groups[grp] if grp != 0xFFFF and grp < len(groups) else 0
        subs.append([len(idx), ic, mesh, part])
        idx.extend(sv + local[k] for k in range(si, si + ic))
    return {'nv': nv, 'ni': len(idx), 'scale': scale, 'subs': subs}, pos, uv, idx


def write_geo(path, pos, uv, idx):
    if len(pos) % 2:
        pos = pos + array('h', [0])
    with open(path + '.tmp', 'wb') as fh:
        fh.write(pos.tobytes())
        fh.write(array('f', uv).tobytes())
        fh.write(idx.tobytes())
    os.replace(path + '.tmp', path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--client', required=True)
    ap.add_argument('--client-json', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    db = a.client_json
    out = a.out
    for d in ('geo', 'tex'):
        os.makedirs(os.path.join(out, d), exist_ok=True)

    files = {}
    root = os.path.join(a.client, 'Art', 'Character')
    for dp, _, fs in os.walk(root):
        for f in fs:
            full = os.path.join(dp, f)
            files[os.path.relpath(full, a.client).replace(os.sep, '\\').lower()] = full

    races = {r['ID']: r for r in table(db, 'Race')}
    regions = {r['ID']: r['EnumName'] for r in table(db, 'ComponentRegion')}
    rects = {}
    for r in table(db, 'ComponentRegionRect'):
        rects.setdefault(r['componentLayoutId'], []).append([r['regionId'], r['rectMinX'], r['rectMinY'], r['rectLimX'], r['rectLimY']])
    displays = {r['ID']: r for r in table(db, 'ItemDisplay')}
    cc = table(db, 'CharacterCustomization')
    combos = sorted({(r['raceId'], r['gender']) for r in cc if r['raceId'] in races and r['gender'] in (0, 1)})

    geo_done, tex_done = {}, {}
    problems = []

    def model(path, race, sex):
        """Path as ItemDisplay or Race names it -> geometry file name (or None)."""
        p = path.replace('/', '\\').lower()
        cands = [p]
        stem = p[:-3] if p.endswith('.m3') else p
        cands.append('%s_%s_%s.m3' % (stem, race['enumName'].lower(), 'mf'[sex]))
        for c in cands:
            if c in files:
                if c not in geo_done:
                    try:
                        meta, pos, uv, idx = parse_m3(open(files[c], 'rb').read())
                    except Exception as err:  # noqa: BLE001
                        problems.append('%s: %s' % (c, err))
                        geo_done[c] = None
                        return None
                    name = c.rsplit('\\', 1)[-1][:-3] + '-' + hashlib.md5(c.encode()).hexdigest()[:6]
                    write_geo(os.path.join(out, 'geo', name + '.bin'), pos, uv, idx)
                    meta['file'] = name
                    geo_done[c] = meta
                return geo_done[c]
        problems.append('model not found: %s' % path)
        return None

    def texture(base, region, race=None, sex=0):
        stem = base[:-4].replace('/', '\\').lower()
        cands = [stem]
        if race:  # some names leave out the race: CHR_Skin_01_Color -> CHR_Skin_01_Mordesh_M_Color
            head, _, tail = stem.rpartition('_')
            cands.append('%s_%s_%s_%s' % (head, race['enumName'].lower(), 'mf'[sex], tail))
        key = next((k for k in (c + '.' + region.lower() + '.tex' for c in cands) if k in files), None)
        if key is None:
            return None
        if key not in tex_done:
            name = hashlib.md5(key.encode()).hexdigest()[:12]
            dst = os.path.join(out, 'tex', name + '.tex')
            if not os.path.exists(dst):
                shutil.copyfile(files[key], dst)
            tex_done[key] = name
        return tex_done[key]

    index = []
    for race_id, sex in combos:
        race = races[race_id]
        body_path = race['femaleAssetPath' if sex else 'maleAssetPath']
        if not body_path:
            continue
        layout = race['componentLayoutIdFemale' if sex else 'componentLayoutIdMale']
        lay = rects.get(layout, [])
        rows = [r for r in cc if r['raceId'] == race_id and r['gender'] == sex]
        body = model(body_path, race, sex)
        if not body:
            continue
        parts, disp = {}, {}
        for r in rows:
            i = r['itemDisplayId']
            if i in disp or i not in displays:
                continue
            it = displays[i]
            e = {}
            if it['skinnedModel']:
                m = model(it['skinnedModel'], race, sex)
                if m:
                    parts[m['file']] = m
                    e['m'] = m['file']
            meshes = [it['modelMeshId%02d' % k] for k in range(4) if it['modelMeshId%02d' % k]]
            if meshes:
                e['mesh'] = meshes
            if it['skinColorMap']:
                tex = {}
                for reg_id, *_ in lay:
                    t = texture(it['skinColorMap'], regions[reg_id], race, sex)
                    if t:
                        tex[reg_id] = t
                if tex:
                    e['tex'] = tex
                if it['skinMaskMap']:
                    # blend weights for the layer; a region without a mask piece is left alone
                    e['mask'] = {reg_id: t for reg_id, *_ in lay if (t := texture(it['skinMaskMap'], regions[reg_id], race, sex))}
            e['slot'] = r['itemSlotId']
            disp[i] = e
        doc = {
            'race': race_id, 'sex': sex, 'body': body, 'parts': parts, 'layout': lay, 'displays': disp,
            'rows': [[r['itemSlotId'], r['itemDisplayId'], r['characterCustomizationLabelId00'], r['value00'],
                      r['characterCustomizationLabelId01'], r['value01']] for r in rows],
        }
        name = '%s-%s' % (race['enumName'].lower(), SEX[sex])
        with open(os.path.join(out, name + '.json'), 'w', encoding='utf-8') as fh:
            json.dump(doc, fh, separators=(',', ':'))
        index.append({'race': race_id, 'sex': sex, 'file': name})
        print(name, 'parts', len(parts), 'displays', len(disp))
    with open(os.path.join(out, 'index.json'), 'w', encoding='utf-8') as fh:
        json.dump(index, fh)
    print('models: %d geometry files, %d textures' % (sum(1 for v in geo_done.values() if v), len(tex_done)))
    for p in sorted(set(problems))[:40]:
        print('  ', p)
    if len(set(problems)) > 40:
        print('   ... %d more' % (len(set(problems)) - 40))


if __name__ == '__main__':
    sys.exit(main())
