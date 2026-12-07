#!/usr/bin/env python3
"""Extract the in-game item tooltip art (frame, quality headers, rarity bars, dividers) and its fonts.

python3 build_tooltip.py --index <ClientData.index> --unpack <bezgelor tools/archive/unpack.py> --out public/ui

Reads UI/SpriteDocs/CRB_Tooltips.xml straight from the client archive, decodes the textures the
item tooltip uses (UI/ToolTips/ToolTips.lua: karItemQualityToHeaderBG/HeaderBar/BorderFrameBG)
and writes ui/tooltip/<sprite>.webp plus ui/tooltip.json with each sprite's nine-slice insets.
The headline font (CubeOffcCond) goes to ui/fonts/. Client data: never commit the output.
"""
import argparse, importlib.util, io, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wstex  # noqa: E402

COLOURS = ['Silver', 'White', 'Green', 'Blue', 'Purple', 'Orange', 'Pink']
WANT = (['sprTooltip_Base', 'sprTooltip_HorzDividerLine', 'sprTooltip_HorzDividerDiagonal']
        + [f'sprTooltip_{k}_{c}' for k in ('Header', 'RarityBar', 'SquareFrame') for c in COLOURS])
FONTS = ['CubeOffcCond.ttf', 'CubeOffcCondLight.ttf']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--index', required=True)
    ap.add_argument('--unpack', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    spec = importlib.util.spec_from_file_location('unpack', a.unpack)
    up = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(up)
    index = up.Index(a.index)
    entries = {e.path.replace('/', '\\').lower(): e for e in index.entries}
    archive = up.ArchiveData(up.archive_path_for(a.index))

    def read(path):
        e = entries.get(path.replace('/', '\\').lower())
        return b''.join(up.file_data(archive, e)) if e else None

    doc = read('UI/SpriteDocs/CRB_Tooltips.xml').decode('utf-8', 'replace')
    os.makedirs(os.path.join(a.out, 'tooltip'), exist_ok=True)
    os.makedirs(os.path.join(a.out, 'fonts'), exist_ok=True)
    meta = {}
    for name, body in re.findall(r'<Sprite Name="([^"]+)"[^>]*>(.*?)</Sprite>', doc, re.S):
        if name not in WANT:
            continue
        f = re.search(r'<Frame ([^>]*)/>', body).group(1)
        at = dict(re.findall(r'(\w+)="([^"]*)"', f))
        tex = read(at['Texture'].replace('.tga', '.tex'))
        if not tex:
            print('missing', name, at['Texture'])
            continue
        img = wstex.load(tex)
        x = [int(at.get(f'x{i}', 0)) for i in range(6)]
        y = [int(at.get(f'y{i}', 0)) for i in range(6)]
        w, h = (x[5] or img.width), (y[5] or img.height)
        img = img.crop((0, 0, min(w, img.width), min(h, img.height)))
        img.save(os.path.join(a.out, 'tooltip', name + '.webp'), 'WEBP', lossless=True)
        # nine-slice insets: left = x3, right = x5 - x4, top = y3, bottom = y5 - y4
        meta[name] = {'w': img.width, 'h': img.height, 'l': x[3], 'r': max(0, x[5] - x[4]), 't': y[3], 'b': max(0, y[5] - y[4])}
    for f in FONTS:
        data = read('UI/Fonts/' + f)
        if data:
            open(os.path.join(a.out, 'fonts', f), 'wb').write(data)
    json.dump(meta, open(os.path.join(a.out, 'tooltip.json'), 'w'), indent=1)
    print(len(meta), 'sprites')


if __name__ == '__main__':
    main()
