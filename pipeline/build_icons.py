#!/usr/bin/env python3
"""Convert the icons the web data uses into WebP files.

python3 build_icons.py --client <unpacked client dir> --icons out/icons.json --out out/icons

<unpacked client dir> must hold UI/Icon/** and UI/Assets/Docs/Sprites/*.xml, as written by
bezgelor's tools/archive/unpack.py (see README). Icon names in the data are sprite names
(e.g. icon_itemarmorlegs_pants_0002); the sprite XML files map name prefixes to folders.
"""
import argparse, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wstex  # noqa: E402


def sprite_map(client):
    files = {}
    for p in glob.glob(os.path.join(client, 'UI', '**', '*.tex'), recursive=True):
        rel = os.path.relpath(p, client).replace(os.sep, '/')
        folder, name = rel.rsplit('/', 1)
        files.setdefault(folder.lower(), {})[name[:-4].lower()] = p
    m = {}
    for x in sorted(glob.glob(os.path.join(client, 'UI', 'Assets', 'Docs', 'Sprites', '*.xml'))):
        text = open(x, encoding='utf-8', errors='replace').read()
        for prefix, path in re.findall(r'<Folder Name="([^"]+)" Path="([^"]+)"', text):
            for f, full in files.get(path.replace('\\', '/').lower(), {}).items():
                m.setdefault((prefix + f).lower(), full)
    # fallback: icon_<folders>_<file> for files under UI/Icon
    for folder, d in files.items():
        if folder.startswith('ui/icon/'):
            key = 'icon_' + folder[8:].replace('/', '')
            for f, full in d.items():
                m.setdefault(key + '_' + f, full)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--client', required=True)
    ap.add_argument('--icons', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--force', action='store_true', help='convert again even if the WebP is newer')
    ap.add_argument('--size', type=int, default=64)
    ap.add_argument('--big', type=int, default=256, help='largest size for housing screenshots')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    m = sprite_map(a.client)
    want = json.load(open(a.icons))
    done = missing = failed = 0
    miss = []
    for name in want:
        src = m.get(name)
        if not src:
            missing += 1
            miss.append(name)
            continue
        dst = os.path.join(a.out, name + '.webp')
        if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src) and not a.force:
            done += 1
            continue
        try:
            img = wstex.load(open(src, 'rb').read())
            size = a.big if name.startswith('icon_housing') else a.size  # housing pictures are screenshots
            if img.width > size or img.height > size:
                img.thumbnail((size, size))
            img.save(dst, 'WEBP', quality=88, method=6)
            done += 1
        except Exception as e:  # noqa: BLE001
            failed += 1
            print('failed', name, e, file=sys.stderr)
    with open(os.path.join(a.out, '..', 'icons-missing.txt'), 'w') as f:
        f.write('\n'.join(miss))
    print(f'icons: {done} written, {missing} without texture, {failed} failed')


if __name__ == '__main__':
    main()
