#!/usr/bin/env python3
"""Character models for the customizer's 3D preview.

python3 build_models.py --client <unpacked client dir> --client-json <DB-json> --out out/models
python3 build_models.py --index <ClientData.index> --unpack <unpack.py> --client-json <DB-json> --out out/models --gear

--gear: instead of the customizer files, the armor of every armor item (chest, legs, head,
shoulders, feet, hands) for every race and sex: <out>/<race>-<sex>-gear.json (displays + parts,
same shape as the customizer file) and <out>/itemdisp.json (item id -> [ItemDisplay id, slot]). Reads the
files straight from the archive. Thousands of models: --budget stops after that many seconds
(exit code 3, progress kept in <out>/gearcache/), run again to go on; --only human-m limits it to
one body.

<unpacked client dir> must hold Art/Character/** and Art/Dev/DyeColor_Skin_Ramp.tex (bezgelor's
tools/archive/unpack.py). For every playable race and sex writes <out>/<race>-<sex>.json and the
geometry of the models it uses (<out>/geo/<name>.bin), and copies the colour textures the
customization options use to <out>/tex/ (the browser decodes them, see web/src/lib/wstex.js).

M3 (models): header 0x630 bytes, offsets relative to its end. +0x200/+0x208 the mesh groups
(u32 ModelMesh ids), +0x250/+0x258 the geometry block:
  +0x18 vertex count (u32), vertex size (u16); +0x20 11 attribute types, +0x2b their offsets,
  +0x6c index size (2 or 4)
  (type 1 = 3 float, 2 = 3 int16, 5 = 2 half float; attribute 0 = position, 8 = uv);
  +0x68 index count; +0x78 index offset; +0x80/+0x88 submeshes (0x70 bytes: first index,
  first vertex, index count, vertex count, +0x1e group index or 0xffff, +0x22 body part,
  e.g. 96 = a Draken's own horns). Data starts 0xd0
  bytes into the block; indices (u16) count from the submesh's first vertex.
Skin textures: an ItemDisplay's skinColorMap (and skinMaskMap, the layer's blend weights) names a texture that the client keeps cut into
regions, <name>.<ComponentRegion>.tex; the race's ComponentRegionRect layout says where each
region goes in the 1024 x 1024 skin atlas that all of the character's meshes use.
"""
import argparse, hashlib, importlib.util, json, os, shutil, struct, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m3skel  # noqa: E402
from array import array

H = 0x630
SEX = ('m', 'f')


ARMOR_LAYOUT = 10  # ComponentRegionRect layout of the armor atlas (regions Armor_*)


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
    # skinning: per vertex 4 bone slots (into the 0x1b0 table from the submesh's first entry) + weights
    lut = struct.unpack_from('<%dH' % q(0x1b0), data, H + q(0x1b8)) if q(0x1b0) else ()
    bidx, bw = bytearray(nv * 4), bytearray(nv * 4)
    if types[4] == 4 and types[5] == 4 and lut:
        for s in range(ns):
            o = base + soff + s * 0x70
            _si, sv, _ic, vc = struct.unpack_from('<4I', data, o)
            first = struct.unpack_from('<H', data, o + 0x10)[0]
            for v in range(sv, sv + vc):
                p = base + v * stride
                for k in range(4):
                    j = first + data[p + offs[4] + k]
                    bidx[v * 4 + k] = lut[j] if j < len(lut) else 0
                bw[v * 4:v * 4 + 4] = data[p + offs[5]:p + offs[5] + 4]
    # index size at +0x6c: 2 (u16) or 4 (u32, big models such as mounts)
    local = struct.unpack_from(('<%dI' if data[g + 0x6c] == 4 else '<%dH') % ni, data, base + ioff)
    idx, subs = array('I'), []
    for s in range(ns):
        o = base + soff + s * 0x70
        si, sv, ic, _vc = struct.unpack_from('<4I', data, o)
        mat = struct.unpack_from('<H', data, o + 0x16)[0]
        grp, _, part = struct.unpack_from('<3H', data, o + 0x1e)
        mesh = groups[grp] if grp != 0xFFFF and grp < len(groups) else 0
        subs.append([len(idx), ic, mesh, part, mat])
        idx.extend(sv + local[k] for k in range(si, si + ic))
    return {'nv': nv, 'ni': len(idx), 'scale': scale, 'subs': subs, 'mats': materials(data)}, pos, uv, idx, (list(bidx), bw)


def materials(data):
    """Per material 's' (samples the skin atlas) or 'a' (the armor atlas). Textures (+0x1c0, 32 bytes
    each) start with a type: 1/2 skin colour/normal, 5/6 armor colour/normal. A material (+0x1f0) names
    its colour and normal texture as two consecutive indices; in materials with the 304 marker they
    follow it, otherwise the first such pair of known type counts. Unknown: 'a'."""
    q = lambda o: struct.unpack_from('<Q', data, o)[0]  # noqa: E731
    tn, toff, mn, moff = q(0x1c0), q(0x1c8), q(0x1f0), q(0x1f8)
    if not mn:
        return []
    types = [struct.unpack_from('<I', data, H + toff + i * 32)[0] & 0xffff for i in range(tn)]
    size = (q(0x258) - moff) // mn if q(0x250) and q(0x258) > moff else 352
    out = []
    for m in range(mn):
        w = struct.unpack_from('<%dH' % (size // 2), data, H + moff + m * size)
        kind = None
        cands = list(range(len(w) - 1))
        for i in range(len(w) - 5):
            if w[i:i + 4] == (304, 0, 0, 0):
                cands = [i + 4] + cands
                break
        for i in cands:
            a, b = w[i], w[i + 1]
            if b == a + 1 and b < tn and types[a] in (1, 5) and types[b] in (2, 6):
                kind = 's' if types[a] == 1 else 'a'
                break
        out.append(kind or 'a')
    return out


def write_geo(path, pos, uv, idx, skin=None):
    """int16 positions (padded to 4 bytes), float uv, uint32 indices, then u8 x4 bone (the model's
    own bone numbers) and u8 x4 weight per vertex."""
    if len(pos) % 2:
        pos = pos + array('h', [0])
    with open(path + '.tmp', 'wb') as fh:
        fh.write(pos.tobytes())
        fh.write(array('f', uv).tobytes())
        fh.write(idx.tobytes())
        if skin:
            fh.write(bytes(skin[0]))
            fh.write(bytes(skin[1]))
    os.replace(path + '.tmp', path)


ARMOR_SLOTS = {1: 'chest', 2: 'legs', 3: 'head', 4: 'shoulder', 5: 'feet', 6: 'hands'}  # ItemSlot ids


def gear_displays(db):
    """ItemDisplay ids of all armor items, and item id -> [display id, slot]. Items without their own
    display take it from ItemDisplaySourceEntry (itemSourceId, item type, level range)."""
    types = {r['ID']: r for r in table(db, 'Item2Type')}
    source = {}
    for r in table(db, 'ItemDisplaySourceEntry'):
        source.setdefault((r['itemSourceId'], r['item2TypeId']), []).append(r)
    ids, item = set(), {}
    for it in table(db, 'Item2'):
        slot = ARMOR_SLOTS.get(types.get(it['item2TypeId'], {}).get('itemSlotId'))
        if not slot:
            continue
        d = it['itemDisplayId']
        if not d:
            rows = source.get((it.get('itemSourceId'), it['item2TypeId']), [])
            lvl = it.get('powerLevel') or it.get('requiredItemLevel') or 0
            rows = sorted(rows, key=lambda r: (not (r['itemMinLevel'] <= lvl <= r['itemMaxLevel']), r['ID']))
            d = next((r['itemDisplayId'] for r in rows if r['itemDisplayId']), 0)
        if d:
            ids.add(d)
            item[it['ID']] = [d, slot]
    return ids, item


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--client', help='unpacked client folder (Art/Character, Art/Dev, Art/Item)')
    ap.add_argument('--index', help='ClientData.index: read straight from the archive instead')
    ap.add_argument('--unpack', help="bezgelor's tools/archive/unpack.py (with --index)")
    ap.add_argument('--client-json', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--gear', action='store_true', help='armor of all armor items instead of the customizer files')
    ap.add_argument('--only', help='one body, e.g. human-m')
    ap.add_argument('--budget', type=float, default=0, help='--gear: stop after this many seconds (exit code 3)')
    a = ap.parse_args()
    db = a.client_json
    out = a.out
    for d in ('geo', 'tex'):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    t0 = time.time()

    # files: lower-case client path -> something readf() can read
    if a.index:
        spec = importlib.util.spec_from_file_location('unpack', a.unpack)
        up = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(up)
        archive = up.ArchiveData(up.archive_path_for(a.index))
        files = {e.path.replace('/', '\\').lower(): e for e in up.Index(a.index).entries}

        def readf(key):
            return b''.join(up.file_data(archive, files[key]))
    else:
        files = {}
        for dp, _, fs in [w for r in ('Character', 'Dev', 'Item') for w in os.walk(os.path.join(a.client, 'Art', r))]:
            for f in fs:
                full = os.path.join(dp, f)
                files[os.path.relpath(full, a.client).replace(os.sep, '\\').lower()] = full

        def readf(key):
            with open(files[key], 'rb') as fh:
                return fh.read()

    def copyf(key, dst):
        with open(dst, 'wb') as fh:
            fh.write(readf(key))

    races = {r['ID']: r for r in table(db, 'Race')}
    regions = {r['ID']: r['EnumName'] for r in table(db, 'ComponentRegion')}
    rects = {}
    for r in table(db, 'ComponentRegionRect'):
        rects.setdefault(r['componentLayoutId'], []).append([r['regionId'], r['rectMinX'], r['rectMinY'], r['rectLimX'], r['rectLimY']])
    displays = {r['ID']: r for r in table(db, 'ItemDisplay')}
    color_sets = {r['ID']: r for r in table(db, 'ItemColorSet')}
    poses = {r['ID']: r for r in table(db, 'ModelPose')}
    params = {r['ID']: r for r in table(db, 'CustomizationParameter')}
    pmap = table(db, 'CustomizationParameterMap')
    ramps = {r['ID']: r for r in table(db, 'DyeColorRamp')}
    ramp_src = files.get('art\\dev\\dyecolor_skin_ramp.tex')
    if ramp_src and not a.gear:  # one row per DyeColorRamp.rampIndex, 256 shades
        copyf('art\\dev\\dyecolor_skin_ramp.tex', os.path.join(out, 'tex', 'dyeramp-skin.tex'))
    cc = table(db, 'CharacterCustomization')
    armor_sets = table(db, 'CharacterCreationArmorSet')
    combos = sorted({(r['raceId'], r['gender']) for r in cc if r['raceId'] in races and r['gender'] in (0, 1)})

    geo_done, tex_done = {}, {}
    gear_ids, itemdisp = set(), {}
    if a.gear:
        gear_ids, itemdisp = gear_displays(db)
        with open(os.path.join(out, 'itemdisp.json'), 'w', encoding='utf-8') as fh:
            json.dump(itemdisp, fh, separators=(',', ':'))
        os.makedirs(os.path.join(out, 'gearcache'), exist_ok=True)
    stopped = False
    problems = []

    body_ids = {}

    def model(path, race, sex, body=None):
        """Path as ItemDisplay or Race names it -> geometry meta (or None). Without `body` the model
        is a body: its skeleton goes into the meta. With `body` (the body's meta) the part's bones
        are matched to the body's."""
        p = path.replace('/', '\\').lower()
        cands = [p]
        stem = p[:-3] if p.endswith('.m3') else p
        cands.append('%s_%s_%s.m3' % (stem, race['enumName'].lower(), 'mf'[sex]))
        for c in cands:
            if c in files:
                if c not in geo_done:
                    try:
                        data = readf(c)
                        meta, pos, uv, idx, skin = parse_m3(data)
                        if body is None:
                            meta['skel'] = m3skel.skeleton(data)
                            body_ids[c] = m3skel.body_ids(data)
                        else:
                            meta['bones'] = m3skel.part_bones(data, body_ids[body['path']])
                    except Exception as err:  # noqa: BLE001
                        problems.append('%s: %s' % (c, err))
                        geo_done[c] = None
                        return None
                    meta['path'] = c
                    meta['skin'] = True
                    name = c.rsplit('\\', 1)[-1][:-3] + '-' + hashlib.md5(c.encode()).hexdigest()[:6]
                    write_geo(os.path.join(out, 'geo', name + '.bin'), pos, uv, idx, skin)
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
            cands.append('%s_%s_%s' % (head, 'mf'[sex], tail))  # armor: AMR_Medium_002A_Color -> ..._002A_M_Color
        key = next((k for k in (c + '.' + region.lower() + '.tex' for c in cands) if k in files), None)
        if key is None:
            return None
        if key not in tex_done:
            name = hashlib.md5(key.encode()).hexdigest()[:12]
            dst = os.path.join(out, 'tex', name + '.tex')
            if not os.path.exists(dst):
                copyf(key, dst)
            tex_done[key] = name
        return tex_done[key]

    index = []
    for race_id, sex in combos:
        race = races[race_id]
        name = '%s-%s' % (race['enumName'].lower(), SEX[sex])
        if a.only and a.only != name:
            continue
        if a.gear and os.path.exists(os.path.join(out, name + '-gear.json')):
            continue
        body_path = race['femaleAssetPath' if sex else 'maleAssetPath']
        if not body_path:
            continue
        layout = race['componentLayoutIdFemale' if sex else 'componentLayoutIdMale']
        lay = rects.get(layout, [])
        rows = [r for r in cc if r['raceId'] == race_id and r['gender'] == sex and not r['flags'] & 1]
        body = model(body_path, race, sex)
        if not body:
            continue
        parts, disp = {}, {}
        arm_lay = rects.get(ARMOR_LAYOUT, [])

        def build(i):
            """Display entry: model, mesh groups, skin layer (tex/mask/dye, only the regions its
            componentRegionFlags name), armor layer (atex/amask on the armor atlas), body type."""
            it = displays[i]
            rf = it['componentRegionFlags']
            on = lambda reg: not rf or (rf >> reg) & 1  # noqa: E731
            e = {}
            if it['skinnedModel']:
                m = model(it['skinnedModel'], race, sex, body)
                if m:
                    parts[m['file']] = m
                    e['m'] = m['file']
            meshes = [it['modelMeshId%02d' % k] for k in range(4) if it['modelMeshId%02d' % k]]
            if meshes:
                e['mesh'] = meshes
            # a "_NONE" choice (e.g. CHR_Mordesh_M_FacialHair_NONE) carries a full-face placeholder
            # texture without mask or region flags: drawing it would cover the dyed face
            if it['skinColorMap'] and not (not rf and not it['skinMaskMap'] and str(it.get('description', '')).upper().endswith('_NONE')):
                tex = {}
                for reg_id, *_ in lay:
                    if on(reg_id) and (t := texture(it['skinColorMap'], regions[reg_id], race, sex)):
                        tex[reg_id] = t
                if tex:
                    e['tex'] = tex
                if it['skinMaskMap']:
                    # blend weights for the layer; a region without a mask piece is left alone
                    e['mask'] = {reg_id: t for reg_id, *_ in lay if on(reg_id) and (t := texture(it['skinMaskMap'], regions[reg_id], race, sex))}
            if it['armorColorMap']:
                atex = {reg_id: t for reg_id, *_ in arm_lay if on(reg_id) and (t := texture(it['armorColorMap'], regions[reg_id], race, sex))}
                if atex:
                    e['atex'] = atex
                    if it['armorMaskMap']:
                        e['amask'] = {reg_id: t for reg_id, *_ in arm_lay if on(reg_id) and (t := texture(it['armorMaskMap'], regions[reg_id], race, sex))}
                    e['prio'] = it['componentPriority']
            # body type: ModelPose Default_BodyType_A-F (body-type keys 0-5) with a weight
            pose = poses.get(it['modelPoseId'])
            if pose and pose['description'].startswith('Default_BodyType_'):
                e['pose'] = ['ABCDEF'.index(pose['description'][-1]), it['modelPoseBlend']]
            # tint: the dye map says how much of the colour set's first ramp replaces the colour
            cset = color_sets.get(it['itemColorSetId'])
            ramp = ramps.get(cset['dyeColorRampId00']) if cset else None
            if ramp and ramp['componentMapEnum'] == 0 and it['skinDyeMap'] and ramp_src:
                dye = {reg_id: t for reg_id, *_ in lay if on(reg_id) and (t := texture(it['skinDyeMap'], regions[reg_id], race, sex))}
                if dye:
                    e['dye'] = dye
                    e['ramp'] = ramp['rampIndex']
            return e

        if a.gear:
            # resumable: the part metas built so far (geometry files exist already)
            cpath = os.path.join(out, 'gearcache', name + '.json')
            cache = json.load(open(cpath, encoding='utf-8')) if os.path.exists(cpath) else {'geo': {}, 'disp': {}}
            for k, v in cache['geo'].items():
                geo_done.setdefault(k, v)
            gdisp = {int(k): v for k, v in cache['disp'].items()}
            for i in sorted(gear_ids):
                if i in gdisp or i not in displays:
                    continue
                if a.budget and time.time() - t0 > a.budget:
                    stopped = True
                    break
                e = build(i)
                if e.get('m') or e.get('atex') or e.get('tex'):
                    e['slot'] = 'armor'
                    gdisp[i] = e
                else:
                    gdisp[i] = None
            used = {e['m'] for e in gdisp.values() if e and e.get('m')}
            cache = {'geo': {k: v for k, v in geo_done.items() if v and v['file'] in used and k != body['path']},
                     'disp': gdisp}
            with open(cpath, 'w', encoding='utf-8') as fh:
                json.dump(cache, fh, separators=(',', ':'))
            if stopped:
                print(name, 'gear: %d of %d displays so far' % (len(gdisp), len(gear_ids)))
                break
            gparts = {v['file']: v for v in cache['geo'].values()}
            doc = {'displays': {i: e for i, e in gdisp.items() if e}, 'parts': gparts}
            # underwear for an empty legs / chest slot: OUTFIT_NAKED_Pants (Human M), OUTFIT_NAKED_Chest (Aurin F), skin layers
            tag = '(%s %s)' % (race['enumName'].lower(), 'mf'[sex])
            naked = {}
            for i, it in displays.items():
                dsc = str(it.get('description', '')).lower()
                for kind, slot in (('outfit_naked_pants', 'legs'), ('outfit_naked_chest', 'chest')):
                    if dsc.startswith(kind) and dsc.endswith(tag) and slot not in naked:
                        e = build(i)
                        if e.get('tex'):
                            e['slot'] = 'under'
                            doc['displays'][i] = e
                            naked[slot] = i
            doc['naked'] = naked
            with open(os.path.join(out, name + '-gear.json'), 'w', encoding='utf-8') as fh:
                json.dump(doc, fh, separators=(',', ':'))
            print(name, 'gear: displays', len(doc['displays']), 'parts', len(gparts))
            continue
        for r in rows:
            i = r['itemDisplayId']
            if i in disp or i not in displays:
                continue
            e = build(i)
            e['slot'] = r['itemSlotId']
            disp[i] = e
        # creation outfits: per class the three gear sets (CharacterCreationArmorSet), armor only
        armor = {}
        for st in armor_sets:
            ids = []
            for k in range(12):
                i = st['itemDisplayId%02d' % k]
                if not i or i not in displays or displays[i]['objectModel']:
                    continue  # weapons (objectModel) are not shown
                if i not in disp:
                    e = build(i)
                    if not (e.get('m') or e.get('atex') or e.get('tex')):
                        continue
                    e['slot'] = 'armor'
                    disp[i] = e
                ids.append(i)
            armor.setdefault(st['classId'], [[], [], []])[st['creationGearSetEnum']] = ids
        # face sliders: [ModelBone id, kind (s scale, r rotation, p position), axis, factor, CustomizationParameter id]
        sliders = []
        for r in sorted(pmap, key=lambda r: (r['dataOrder'], r['ID'])):
            if r['raceId'] != race_id or r['genderEnum'] != sex or r['customizationParameterId'] not in params:
                continue
            pr = params[r['customizationParameterId']]
            for kind, keys in (('s', ('sclX', 'sclY', 'sclZ')), ('r', ('rotX', 'rotY', 'rotZ')), ('p', ('posX', 'posY', 'posZ'))):
                for axis, k in enumerate(keys):
                    if pr[k]:
                        sliders.append([r['modelBoneId'], kind, axis, pr[k], r['customizationParameterId']])
        doc = {
            'race': race_id, 'sex': sex, 'body': body, 'parts': parts, 'layout': lay, 'displays': disp, 'sliders': sliders,
            'armor': armor, 'alayout': arm_lay,
            'rows': [[r['itemSlotId'], r['itemDisplayId'], r['characterCustomizationLabelId00'], r['value00'],
                      r['characterCustomizationLabelId01'], r['value01']] for r in rows],
        }
        with open(os.path.join(out, name + '.json'), 'w', encoding='utf-8') as fh:
            json.dump(doc, fh, separators=(',', ':'))
        index.append({'race': race_id, 'sex': sex, 'file': name})
        print(name, 'parts', len(parts), 'displays', len(disp))
    if a.gear:
        print('gear: %d geometry files, %d textures this run, %.0f s' % (sum(1 for v in geo_done.values() if v), len(tex_done), time.time() - t0))
        for p in sorted(set(problems))[:20]:
            print('  ', p)
        return 3 if stopped else 0
    with open(os.path.join(out, 'index.json'), 'w', encoding='utf-8') as fh:
        json.dump(index, fh)
    print('models: %d geometry files, %d textures' % (sum(1 for v in geo_done.values() if v), len(tex_done)))
    for p in sorted(set(problems))[:40]:
        print('  ', p)
    if len(set(problems)) > 40:
        print('   ... %d more' % (len(set(problems)) - 40))


if __name__ == '__main__':
    sys.exit(main())
