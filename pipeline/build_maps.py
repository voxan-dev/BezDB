#!/usr/bin/env python3
"""Zone maps as WebP images, for the spawn points on detail pages.

python3 build_maps.py --client <unpacked client dir> --jh jabbithole.sqlite --out out/maps

<unpacked client dir> must hold UI/Maps/<folder>/UI_CRB_Revealed.tex (bezgelor's
tools/archive/unpack.py, glob 'UI/Maps/**'). Each zone in the Jabbithole dump names its map
folder (zones.mapasset) and its bounds in world units. The texture is square: it shows a
square of side max(east - west, south - north) around the middle of those bounds
(checked against MapZonePOI positions). Writes <out>/<mapasset>.webp.
"""
import argparse, glob, os, sqlite3, struct

from PIL import Image

HEADER = 112
DXT1, DXT5 = 13, 15


def mip_bytes(w, h, fmt):
    return ((w + 3) // 4) * ((h + 3) // 4) * (8 if fmt == DXT1 else 16)


def load(path):
    tex = open(path, 'rb').read()
    magic, _v, w, h, _d, _s, levels, fmt = struct.unpack_from('<4s7I', tex, 0)
    if magic != b'XFG\x00' or fmt not in (DXT1, DXT5):
        raise ValueError('format %r %d' % (magic, fmt))
    if w != h:
        print('note: %s is %d x %d, not square' % (path, w, h))
    n = mip_bytes(w, h, fmt)  # the largest level is stored last
    return Image.frombytes('RGBA', (w, h), tex[-n:], 'bcn', 1 if fmt == DXT1 else 3).convert('RGB')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--client', required=True)
    ap.add_argument('--jh', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--size', type=int, default=2048)
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    files = {}
    for p in glob.glob(os.path.join(a.client, 'UI', 'Maps', '*', '*.tex')):
        folder, name = p.replace(os.sep, '/').rsplit('/', 2)[-2:]
        if name.lower() == 'ui_crb_revealed.tex':
            files[folder.lower()] = p
    assets = {r[0].lower() for r in sqlite3.connect(a.jh).execute("select mapasset from zones where mapasset <> ''")}
    done = missing = failed = 0
    for asset in sorted(assets):
        dst = os.path.join(a.out, asset + '.webp')
        if os.path.exists(dst) and not a.force:
            done += 1
            continue
        src = files.get(asset)
        if not src:
            missing += 1
            continue
        try:
            im = load(src)
        except Exception as err:  # noqa: BLE001
            print('skip', asset, err)
            failed += 1
            continue
        im.resize((a.size, a.size), Image.LANCZOS).save(dst + '.tmp', 'WEBP', quality=80, method=4)
        os.replace(dst + '.tmp', dst)
        done += 1
    print('maps: %d written, %d without texture, %d failed' % (done, missing, failed))


if __name__ == '__main__':
    main()
