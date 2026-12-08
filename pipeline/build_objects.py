#!/usr/bin/env python3
"""3D models for mounts, pets, housing decor and items with an object model (weapons, ...).

python3 build_objects.py --index <ClientData.index> --unpack <bezgelor tools/archive/unpack.py>
    --client-json <DB-json> --jh <jabbithole.sqlite> --out out/objects

Reads the models and their textures straight from the client archive (no unpacking to disk).
  mount / pet: jabbithole game_preview_creature_id -> Creature2 -> Creature2DisplayGroupEntry
               -> Creature2DisplayInfo (assetPath, assetTexture00/01 for the texture slots
               modelTextureId00/01, modelMeshId00-..)
  decor:       HousingDecorInfo.creature2IdActiveProp (creature) or jabbithole hookassetid /
               HousingDecorInfo.hookAssetId -> HookAsset.asset
  hoverboard:  game_preview_hoverboard_item_id -> ItemDisplay (objectModel, skinColorMap)
  item:        Item2.itemDisplayId (or ItemDisplaySourceEntry) -> ItemDisplay.objectModel (objectTexture0/1 for
               modelTextureIdObject00/01)
M3 textures (+0x1c0, 32 bytes each): u16 slot (0xffff fixed, else replaceable by a display's
texture with that modelTextureId), u16 kind (0 colour, 1 normal), ..., +0x10 u64 path length
(UTF-16 chars), +0x18 u64 offset of the path behind the table. A material names its colour
and normal texture through its descriptions (see colour_textures).

Writes <out>/index.json {mounts|pets|decor: {jabbithole id: model key}, items|mountitems: {game id: model key}}, per model
<out>/m/<key>.json {nv, ni, scale, subs: [[first index, count, material]], tex: [texture per
material]} and <out>/geo/<key>.bin (build_models.write_geo layout, no skin), <out>/tex/<hash>.tex.
"""
import argparse, hashlib, importlib.util, json, os, re, sqlite3, struct, sys
from array import array

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_models import H, parse_m3, write_geo  # noqa: E402


def table(d, name):
    return list(json.load(open(os.path.join(d, name + '.json'), encoding='utf-8')).values())[0]


def m3_textures(data):
    q = lambda o: struct.unpack_from('<Q', data, o)[0]  # noqa: E731
    tn, toff = q(0x1c0), q(0x1c8)
    sb = H + toff + tn * 32
    out = []
    for i in range(tn):
        t, = struct.unpack_from('<I', data, H + toff + i * 32)
        n, o = struct.unpack_from('<QQ', data, H + toff + i * 32 + 16)
        out.append((t & 0xffff, t >> 16, data[sb + o:sb + o + n * 2].decode('utf-16le', 'replace').strip('\x00 ')))
    return out


def colour_textures(data, texs):
    """Per material the index of its colour texture (or None). Materials (+0x1f0) are 0x30 bytes:
    +0x20 u64 count and +0x28 u64 offset (behind the material array) of 0x128-byte descriptions
    that start with u16 colour and u16 normal texture index (0xffff none)."""
    q = lambda o: struct.unpack_from('<Q', data, o)[0]  # noqa: E731
    mn, moff = q(0x1f0), q(0x1f8)
    base = H + moff + mn * 0x30
    out = []
    for m in range(mn):
        n, o = q(H + moff + m * 0x30 + 0x20), q(H + moff + m * 0x30 + 0x28)
        hit = None
        for k in range(min(n, 16)):
            c, = struct.unpack_from('<H', data, base + o + k * 0x128)
            if c < len(texs) and texs[c][1] == 0 and (texs[c][2] or texs[c][0] != 0xffff):
                hit = c
                break
        out.append(hit)
    return out


def uv_set2(data):
    """The second UV set (vertex attribute 9) as [u, v, ...], or None."""
    q = lambda o: struct.unpack_from('<Q', data, o)[0]  # noqa: E731
    if q(0x250) < 1:
        return None
    g = H + q(0x258)
    nv, stride = struct.unpack_from('<IH', data, g + 0x18)
    if data[g + 0x20 + 9] != 5:
        return None
    o9, base = data[g + 0x2b + 9], g + 0xd0
    out = array('f')
    for i in range(nv):
        out.extend(struct.unpack_from('<2e', data, base + i * stride + o9))
    return out


def material_layers(data, texs):
    """Per material (hidden, [colour texture index per layer], [normal texture index per layer]). A material has up to four layers
    (descriptions), mixed per vertex by the second vertex colour (byte 2 layer 0, byte 1 layer 1,
    byte 0 layer 2, byte 3 layer 3). Effect materials (additive glow, holograms, light cones:
    header +0x0c = 2, or +0x14 = 4 or 7) are left out, the viewer has no such shaders."""
    q = lambda o: struct.unpack_from('<Q', data, o)[0]  # noqa: E731
    mn, moff = q(0x1f0), q(0x1f8)
    base = H + moff + mn * 0x30
    out = []
    for m in range(mn):
        mo = H + moff + m * 0x30
        kind, = struct.unpack_from('<I', data, mo + 0x0c)
        fx, = struct.unpack_from('<I', data, mo + 0x14)
        n, o = q(mo + 0x20), q(mo + 0x28)
        layers, norms = [], []
        for k in range(min(n, 4)):
            c, nm = struct.unpack_from('<HH', data, base + o + k * 0x128)
            ok = c < len(texs) and texs[c][1] == 0 and (texs[c][2] or texs[c][0] != 0xffff)
            layers.append(c if ok else None)
            norms.append(nm if nm < len(texs) and texs[nm][1] == 1 else None)
        # a fx-7 material with only blank textures is a glass shell (Orbitron ball): drawn as glass
        isblank = lambda c: c is not None and '\\blank' in (texs[c][2] or '').lower()  # noqa: E731
        blank = layers and any(isblank(c) for c in layers)
        # glass layers: the blank ones (snow globe: glass + a snow layer at the bottom)
        if fx == 7 and blank and kind != 2:
            layers = [None if isblank(c) else c for c in layers]
        out.append(('glass' if fx == 7 and blank and kind != 2 else kind == 2 or fx in (4, 7), layers, norms, fx))
    return out


LAYER_BYTE = (2, 1, 0, 3)


def layer_weights(data):
    """Second vertex colour (attribute 7, 4 bytes) of every vertex, or None."""
    q = lambda o: struct.unpack_from('<Q', data, o)[0]  # noqa: E731
    g = H + q(0x258)
    nv, stride = struct.unpack_from('<IH', data, g + 0x18)
    types, offs = data[g + 0x20:g + 0x2b], data[g + 0x2b:g + 0x36]
    if types[7] != 4:
        return None
    base = g + 0xd0 + offs[7]
    return [data[base + i * stride:base + i * stride + 4] for i in range(nv)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--index', required=True)
    ap.add_argument('--unpack', required=True)
    ap.add_argument('--client-json', required=True)
    ap.add_argument('--jh', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--resume', action='store_true', help='keep models already written (for runs cut short)')
    ap.add_argument('--lang', help='folder with en-US.bin / de-DE.bin (/ fr-FR.bin) for mount item names')
    a = ap.parse_args()
    import wslang
    lang = {}
    for k, f in (('en', 'en-US.bin'), ('de', 'de-DE.bin'), ('fr', 'fr-FR.bin')):
        p = os.path.join(a.lang, f) if a.lang else ''
        lang[k] = wslang.read(p) if p and os.path.exists(p) else {}
    spec = importlib.util.spec_from_file_location('unpack', a.unpack)
    up = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(up)
    index = up.Index(a.index)
    entries = {e.path.replace('/', '\\').lower(): e for e in index.entries}
    archive = up.ArchiveData(up.archive_path_for(a.index))

    def read(path):
        e = entries.get(path.replace('/', '\\').lower())
        if not e:
            return None
        try:
            return b''.join(up.file_data(archive, e))
        except Exception:  # noqa: BLE001
            return None

    db = a.client_json
    out = a.out
    for d in ('geo', 'tex', 'm'):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    jh = sqlite3.connect(a.jh)

    # what to build: kind -> {jabbithole id: (m3 path, {texture slot: path}, [mesh ids])}
    want = {'mounts': {}, 'pets': {}, 'decor': {}, 'items': {}}
    c2 = {r['ID']: r for r in table(db, 'Creature2')}
    dinfo = {r['ID']: r for r in table(db, 'Creature2DisplayInfo')}
    groups = {}
    for r in table(db, 'Creature2DisplayGroupEntry'):
        groups.setdefault(r['creature2DisplayGroupId'], []).append(r)

    def creature(cid):
        c = c2.get(int(cid or 0)) if cid and int(cid) < 0xffffffff else None
        if not c:
            return None
        for g in sorted(groups.get(c['creature2DisplayGroupId'], []), key=lambda g: -g.get('weight', 0)):
            d = dinfo.get(g['creature2DisplayInfoId'])
            if d and d['assetPath']:
                tex = {d['modelTextureId%02d' % k]: d['assetTexture%02d' % k] for k in range(6)
                       if d.get('modelTextureId%02d' % k) and d.get('assetTexture%02d' % k)}
                meshes = [d[k] for k in sorted(d) if k.startswith('modelMeshId') and d[k]]
                if d.get('colorShiftTexturePath'):
                    # colour variants (Grinder (Blue) …): a 16x16x16 colour LUT over the textures of
                    # the slots in colorShiftTextureIdMask (bit per slot, 0 = all)
                    tex['lut'] = (d['colorShiftTexturePath'], d.get('colorShiftTextureIdMask') or 0)
                return d['assetPath'], tex, meshes
        return None

    for kind in ('mounts', 'pets'):
        for jid, cid in jh.execute(f'select id, game_preview_creature_id from {kind}'):
            if (m := creature(cid)):
                want[kind][int(jid)] = m
    mesh_names = {r['ID']: re.sub(r'\d+$', '', r['EnumName'] or '') for r in table(db, 'ModelMesh')}
    # Base_Male/Base_Female and Mesh_CharacterNN are all whole-body variants of one family: a
    # listed Mesh_Character06 (Equivar Technophage) hides the default Base_Male body (mane, leg
    # wraps) and a listed Base_Male (Falkrin) hides the default Mesh_Character03
    BODY = {'Base_Male', 'Base_Female', 'Mesh_Character'}
    fam = lambda m: 'Body' if mesh_names.get(m) in BODY else mesh_names.get(m, m)  # noqa: E731
    mesh_full = {r['ID']: r['EnumName'] or '' for r in table(db, 'ModelMesh')}
    hooks = {r['ID']: r for r in table(db, 'HookAsset')}
    # decor: a creature prop (traps, ...) if it has one, else the hook asset (jabbithole's hookassetid
    # or, where that is 0, HousingDecorInfo.hookAssetId)
    hdi = {r['ID']: r for r in table(db, 'HousingDecorInfo')}
    for jid, gid, hid in jh.execute('select id, game_id, hookassetid from housing_decors'):
        info = hdi.get(int(gid or 0)) or {}
        if (m := creature(info.get('creature2IdActiveProp'))):
            want['decor'][int(jid)] = m
            continue
        h = hooks.get(int(hid or 0) or info.get('hookAssetId') or 0)
        if h and h['asset'] and h['asset'].lower().endswith('.m3'):
            want['decor'][int(jid)] = (h['asset'], {}, [])
    disp = {r['ID']: r for r in table(db, 'ItemDisplay')}
    items = {r['ID']: r for r in table(db, 'Item2')}
    color_sets = {r['ID']: r for r in table(db, 'ItemColorSet')}
    ramps = {r['ID']: r for r in table(db, 'DyeColorRamp')}

    def board_over(d):
        """Hoverboard display: colour pieces, dye map and the colour set's three armor-ramp rows."""
        if not d['skinColorMap']:
            return {}
        o = {'*': d['skinColorMap']}
        cs = color_sets.get(d.get('itemColorSetId'))
        if cs and d.get('skinDyeMap'):
            o['dye'] = d['skinDyeMap']
            o['ramps'] = [ramps[cs['dyeColorRampId%02d' % k]]['rampIndex'] if ramps.get(cs['dyeColorRampId%02d' % k]) else -1 for k in range(3)]
        return o

    # items without their own display (most weapons): ItemDisplaySourceEntry by itemSourceId,
    # item2TypeId and level range
    source = {}
    for r in table(db, 'ItemDisplaySourceEntry'):
        source.setdefault((r['itemSourceId'], r['item2TypeId']), []).append(r)

    def display_of(it):
        if it['itemDisplayId']:
            return disp.get(it['itemDisplayId'])
        rows = source.get((it.get('itemSourceId'), it.get('item2TypeId')), [])
        lvl = it.get('powerLevel') or it.get('requiredItemLevel') or 0
        for r in sorted(rows, key=lambda r: (not (r['itemMinLevel'] <= lvl <= r['itemMaxLevel']), r['ID'])):
            if r['itemDisplayId'] and disp.get(r['itemDisplayId']):
                return disp[r['itemDisplayId']]
        return None

    def item_model(gid):
        it = items.get(int(gid or 0))
        d = display_of(it) if it else None
        if d and d['objectModel']:
            tex = {d['modelTextureIdObject%02d' % k]: d['objectTexture%d' % k] for k in range(2)
                   if d.get('modelTextureIdObject%02d' % k) and d.get('objectTexture%d' % k)}
            return d['objectModel'], tex, []
        return None

    # hoverboards: game_preview_hoverboard_item_id is an ItemDisplay (objectModel, colour in skinColorMap)
    for jid, did in jh.execute("select id, game_preview_hoverboard_item_id from mounts where is_hoverboard = 't'"):
        d = disp.get(int(did or 0))
        if d and d['objectModel']:
            want['mounts'][int(jid)] = (d['objectModel'], board_over(d), [])
    # mount items: ItemSpecial.spell4IdOnActivate -> effect 125 (unlock mount, dataBits00 = mount spell)
    # -> effect 36 (summon mount: dataBits00 Creature2, dataBits04 hoverboard ItemDisplay)
    effects = {}
    for e in table(db, 'Spell4Effects'):
        effects.setdefault(e['spellId'], []).append(e)
    special = {r['ID']: r for r in table(db, 'ItemSpecial')}

    def board(did):
        d = disp.get(int(did or 0))
        if d and d['objectModel']:
            return d['objectModel'], board_over(d), []
        return None

    def mount_item(gid):
        it = items.get(int(gid or 0))
        sp = special.get(it['itemSpecialId00']) if it else None
        for e in effects.get(sp['spell4IdOnActivate'], []) if sp else []:
            if e['effectType'] != 125:
                continue
            for e2 in effects.get(e['dataBits00'], []):
                if e2['effectType'] == 36:
                    return board(e2['dataBits04']) if e2.get('dataBits04') else creature(e2['dataBits00'])
        return None

    # item pages are keyed by game id (Item2.ID), so is this index
    for gid in items:
        if (m := item_model(gid) or mount_item(gid)):
            want['items'][gid] = m
    # every mount item of the client (Jabbithole lacks the later ones): by game id, with names
    want['mountitems'] = {}
    mount_list = []
    for gid in sorted(items):
        if (m := mount_item(gid)):
            want['mountitems'][gid] = m
            it = items[gid]
            mount_list.append({'id': gid, 'n': lang['en'].get(it['localizedTextIdName']), 'nd': lang['de'].get(it['localizedTextIdName']),
                               'nf': lang['fr'].get(it['localizedTextIdName']),
                               'i': (it.get('buttonIcon') or '').split(':')[-1].lower() or None, 'q': it.get('itemQualityId')})

    index_out = {k: {} for k in want}
    done, failed, texdone = {}, 0, {}

    # hoverboard colours are cut into regions (<name>.Hoverboard_<Region>.tex) placed by
    # ComponentRegionRect layout 13 (the viewer puts the pieces together)
    board_rects = [(r['regionId'], r['rectMinX'], r['rectMinY'], r['rectLimX'], r['rectLimY'])
                   for r in table(db, 'ComponentRegionRect') if r['componentLayoutId'] == 13]
    board_names = {28: 'Main', 29: 'Front', 30: 'Back', 31: 'Sides', 10: 'Base', 11: 'DecalLrg', 12: 'DecalSml', 13: 'Trim'}

    def copy_tex(p):
        b = read(p)
        if not b or b[:3] != b'XFG':
            return None
        th = hashlib.sha1(p.lower().encode()).hexdigest()[:12]
        dest = os.path.join(out, 'tex', th + '.tex')
        if not os.path.exists(dest):
            with open(dest, 'wb') as fh:
                fh.write(b)
        return th

    def board_atlas(path, dye=None):
        """[[x, y, w, h, texture, decal, dye texture], ...]: the browser puts the pieces together."""
        stem, pieces = path[:-4], []
        for rid, x0, y0, x1, y1 in sorted(board_rects, key=lambda r: r[0] in (11, 12)):
            th = copy_tex(f'{stem}.Hoverboard_{board_names.get(rid, "")}.tex')
            if not th:
                continue
            dh = copy_tex(f'{dye[:-4]}.Hoverboard_{board_names.get(rid, "")}.tex') if dye else None
            pieces.append([x0, y0, x1 - x0, y1 - y0, th, int(rid in (11, 12)), dh])
        return pieces or None

    def lut_tex(path):
        """tex/lut-<hash>.bin: the LUT's 16x16x16 texels as RGBA (red fastest); the file stores BGRA."""
        h = 'lut-' + hashlib.sha1(path.lower().encode()).hexdigest()[:12]
        dest = os.path.join(out, 'tex', h + '.bin')
        if not os.path.exists(dest):
            b = read(path)
            if not b or b[:3] != b'XFG' or len(b) < 16384:
                return None
            d = bytearray(b[-16384:])
            d[0::4], d[2::4] = d[2::4], d[0::4]
            for i in range(3, len(d), 4):
                d[i] = 255
            with open(dest, 'wb') as fh:
                fh.write(d)
        return h

    def tex_file(path):
        if path in texdone:
            return texdone[path]
        h = hashlib.sha1(path.lower().encode()).hexdigest()[:12]
        dest = os.path.join(out, 'tex', h + '.tex')
        if not os.path.exists(dest):
            b = read(path)
            if not b or b[:3] != b'XFG':
                texdone[path] = None
                return None
            with open(dest, 'wb') as fh:
                fh.write(b)
        texdone[path] = h
        return h

    for kind, objs in want.items():
        for jid, (path, over, meshes) in objs.items():
            key = hashlib.sha1(json.dumps([path.lower(), sorted(over.items(), key=str), meshes], default=str).encode()).hexdigest()[:12]
            if key not in done and a.resume and os.path.exists(os.path.join(out, 'm', key + '.json')):
                done[key] = True
            if key not in done:
                done[key] = False
                data = read(path)
                if data:
                    try:
                        meta, pos, uv, idx, _skin = parse_m3(data)
                        texs = m3_textures(data)
                        layers = material_layers(data, texs)
                        wts = layer_weights(data)
                        uv2 = uv_set2(data)
                    except Exception:  # noqa: BLE001
                        meta = None
                    if meta:
                        # mesh variants come in families (Mesh_Character01-.., Armor_Item01-..):
                        # a family with a listed mesh shows that one, else its default (bit 0x10000)
                        mset = {m & 0xffff for m in meshes}
                        lfam = {fam(m) for m in mset}
                        # a replacement body (Armor_Item03 and up, e.g. the Astrosaurus on the Velocirex
                        # rig) with no body or rider mesh listed: the rig's default meshes (body, crest,
                        # components) stay hidden, only the listed meshes show
                        replaced = 'Body' not in lfam and any(
                            fam(m) == 'Armor_Item' and int(re.sub(r'\D', '', mesh_full.get(m, '0')) or 0) >= 3 for m in mset)
                        # FXn meshes are extras (flower cards, crystals): only when the display lists
                        # them (Primal Strider), never by default (pink cards on the Equivar)
                        subs = [s for s in meta['subs'] if fam(s[2] & 0xffff) != 'FX' or (s[2] & 0xffff) in mset]
                        subs = [s for s in subs if not s[2] or (s[2] & 0xffff) in mset
                                or (not replaced and s[2] & 0x10000 and fam(s[2] & 0xffff) not in lfam
                                    # Component_* are mount flair slots: only when listed (snow-globe
                                    # shell on the Orbitron (Classic))
                                    and not str(fam(s[2] & 0xffff)).startswith('Component_'))]
                        def resolve(ci):
                            if ci is None:
                                # no colour texture of its own: a hoverboard's display colour (pieces + dye)
                                pcs = board_atlas(over['*'], over.get('dye')) if over.get('*') else None
                                return {'p': pcs, 'r': over.get('ramps')} if pcs else None
                            slot, _, p = texs[ci]
                            # '*': the display's colour replaces every replaceable colour texture
                            o = over.get(slot) or (over.get('*') if slot != 0xffff else None)
                            if o and o == over.get('*') and not read(o):
                                # hoverboard colour: kept in region pieces (+ dye)
                                pcs = board_atlas(o, over.get('dye'))
                                return {'p': pcs, 'r': over.get('ramps')} if pcs else None
                            return tex_file(o or p) if o or p else None

                        # split every submesh by material layer (per triangle the layer with the
                        # most vertex weight); effect materials are left out
                        tex, vmat, vslot, nidx, osubs, decals, adds, fxmats, nrms, acut, b1 = [], {}, {}, array('I'), [], set(), set(), set(), {}, set(), set()

                        def is_decal(ci):
                            if ci is None:
                                return False
                            slot, _, p = texs[ci]
                            return 'decal' in (over.get(slot) or p or '').lower()

                        def lut_on(mat, k):
                            sl, mask = vslot.get((mat, k)), over['lut'][1]
                            return sl is not None and sl != 0xffff and (not mask or mask >> sl & 1)
                        for first, count, msh, _p, mat in subs:
                            hidden, lay, nrm, blend = layers[mat] if mat < len(layers) else (False, [], [], 0)
                            if hidden == 'glass':
                                nrm = []
                                if all(c is None for c in lay):
                                    lay = [None]
                            elif hidden:
                                continue
                            lay = lay or [None]
                            groups = {}
                            if len(lay) > 1 and wts:
                                for t in range(first, first + count, 3):
                                    tri = idx[t:t + 3]
                                    sc = [sum(wts[v][LAYER_BYTE[k]] for v in tri) for k in range(len(lay))]
                                    groups.setdefault(max(range(len(lay)), key=sc.__getitem__), []).extend(tri)
                            else:
                                groups[0] = idx[first:first + count]
                            # decal layers (path with "decal") are their own quads lying on the body: drawn
                            # with the decal's alpha (see-through where it has none), nothing underneath
                            for k, tris in sorted(groups.items()):
                                if (mat, k) not in vmat:
                                    ci = lay[k] if lay[k] is not None or hidden == 'glass' else next((c for c in lay if c is not None), None)
                                    vmat[(mat, k)] = len(tex)
                                    vslot[(mat, k)] = texs[ci][0] if ci is not None else None
                                    if k and is_decal(lay[k]):
                                        decals.add(len(tex))
                                    # FX textures (Art\FX\: lightning, glow) are light, not paint: drawn
                                    # additively, black = see-through (Orbitron's shock shell)
                                    if blend == 3 or (ci is not None and texs[ci][0] == 0xffff and '\\fx\\' in (texs[ci][2] or '').lower()):
                                        adds.add(len(tex))
                                    # material +0x14 = 2: cut out by the colour texture's alpha (chain-link
                                    # fence shell of the Orbitron (Freelancer))
                                    elif blend == 2:
                                        acut.add(len(tex))
                                    elif blend == 1:
                                        # mode 1: the viewer draws a dark texture (snowflakes on black) as light
                                        b1.add(len(tex))
                                    tex.append(resolve(ci))
                                    # the normal map's alpha cuts out mane strands and fringes (Equivar):
                                    # the viewer looks at it and uses it where it is a cut-out mask
                                    ni = nrm[k] if k < len(nrm) else None
                                    if ni is not None:
                                        np_ = over.get(texs[ni][0]) if texs[ni][0] != 0xffff else None
                                        nh = tex_file(np_ or texs[ni][2]) if (np_ or texs[ni][2]) else None
                                        if nh:
                                            nrms[len(tex) - 1] = nh
                                # the display's FX meshes (crystals, glow pieces) are drawn see-through
                                if fam(msh & 0xffff) == 'FX' and vmat[(mat, k)] not in adds:
                                    fxmats.add(vmat[(mat, k)])
                                if k and uv2 is not None and isinstance(tex[vmat[(mat, k)]], dict):
                                    # a hoverboard's second layer is its decal (GoGo bunny): it samples
                                    # the decal pieces of the atlas through the second UV set
                                    decals.add(vmat[(mat, k)])
                                    remap = {}
                                    for v in tris:
                                        if v not in remap:
                                            remap[v] = len(pos) // 3
                                            pos.extend(pos[3 * v:3 * v + 3])
                                            uv.extend(uv2[2 * v:2 * v + 2])
                                    tris = [remap[v] for v in tris]
                                osubs.append([len(nidx), len(tris), vmat[(mat, k)]])
                                nidx.extend(tris)
                        lut = over.get('lut')
                        lut_file = lut_tex(lut[0]) if lut else None
                        if osubs:
                            write_geo(os.path.join(out, 'geo', key + '.bin'), pos, uv, nidx)
                            doc = {'nv': len(pos) // 3, 'ni': len(nidx), 'scale': meta['scale'], 'subs': osubs, 'tex': tex}
                            if decals:
                                doc['decal'] = sorted(decals)
                            if adds:
                                doc['add'] = sorted(adds)
                            if b1 - decals:
                                doc['b1'] = sorted(b1 - decals)
                            if acut - decals:
                                doc['acut'] = sorted(acut - decals)
                            if nrms:
                                doc['nrm'] = {str(k): v for k, v in sorted(nrms.items())}
                            if fxmats - decals:
                                doc['fx'] = sorted(fxmats - decals)
                            if lut_file:
                                doc['lut'] = {'t': lut_file, 'm': sorted({vmat[mk] for mk in vmat if lut_on(mk[0], mk[1])})}
                            with open(os.path.join(out, 'm', key + '.json'), 'w') as fh:
                                json.dump(doc, fh, separators=(',', ':'))
                            done[key] = True
                if not done[key]:
                    failed += 1
            if done[key]:
                index_out[kind][jid] = key
    b = read('Art/Dev/DyeColor_Armor_Ramp.tex')
    if b:
        with open(os.path.join(out, 'tex', 'dyeramp-armor.tex'), 'wb') as fh:
            fh.write(b)
    archive.close()
    with open(os.path.join(out, 'index.json'), 'w') as fh:
        json.dump(index_out, fh, separators=(',', ':'))
    with open(os.path.join(out, 'mountitems.json'), 'w', encoding='utf-8') as fh:
        json.dump([m for m in mount_list if m['id'] in index_out['mountitems']], fh, ensure_ascii=False, separators=(',', ':'))
    print('objects:', {k: len(v) for k, v in index_out.items()}, 'models', sum(done.values()), 'failed', failed,
          'textures', sum(1 for v in texdone.values() if v))


if __name__ == '__main__':
    sys.exit(main())
