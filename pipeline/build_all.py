#!/usr/bin/env python3
"""Run the whole data pipeline: client archives + Jabbithole dump -> web/public/{data,icons,maps,models}.

python3 pipeline/build_all.py \\
    --client "<WildStar>/Patch" \\
    --jabbithole jabbithole-data-reloaded-users-free.sql \\
    --bezgelor <bezgelor checkout> \\
    --work <scratch dir> \\
    --out web/public

Uses bezgelor's tools/archive/unpack.py and tools/tbl_extractor/tbl_extractor.py for the client
archives and tables. Steps whose output already exists are skipped; pass --fresh to redo all.
Needs Python 3.8+, numpy and Pillow (for the icons).
"""
import argparse, json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(*cmd):
    print('>', ' '.join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True)


def creation_armor_folders(db):
    def rows(name):
        with open(os.path.join(db, name + '.json'), encoding='utf-8') as fh:
            r = json.load(fh)
        return r if isinstance(r, list) else next(iter(r.values()))
    disp = {r['ID']: r for r in rows('ItemDisplay')}
    out = set()
    for st in rows('CharacterCreationArmorSet'):
        for k in range(12):
            it = disp.get(st['itemDisplayId%02d' % k])
            if it and it['skinnedModel'] and not it['objectModel']:
                for f in ('skinnedModel', 'armorColorMap', 'armorMaskMap', 'skinColorMap'):
                    if it[f]:
                        out.add(it[f].replace('\\', '/').rsplit('/', 1)[0])
    return sorted(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--client', required=True, help='the WildStar Patch folder (ClientData.index, ClientDataEN/DE.index)')
    ap.add_argument('--jabbithole', required=True, help='Jabbithole PostgreSQL dump (.sql)')
    ap.add_argument('--bezgelor', required=True, help='a bezgelor checkout, for its archive and table tools')
    ap.add_argument('--work', required=True, help='scratch folder for unpacked client files (several hundred MB)')
    ap.add_argument('--out', required=True, help='where data/ and icons/ go, normally web/public')
    ap.add_argument('--fresh', action='store_true')
    a = ap.parse_args()
    py = sys.executable
    unpack = os.path.join(a.bezgelor, 'tools', 'archive', 'unpack.py')
    tbl = os.path.join(a.bezgelor, 'tools', 'tbl_extractor', 'tbl_extractor.py')
    w = a.work
    os.makedirs(w, exist_ok=True)
    if a.fresh:
        for d in ('client', 'DB-json', 'lang'):
            shutil.rmtree(os.path.join(w, d), ignore_errors=True)
    idx = lambda n: os.path.join(a.client, n + '.index')

    if not os.path.isdir(os.path.join(w, 'client', 'DB')):
        run(py, '-I', unpack, 'extract', idx('ClientData'), 'DB/*.tbl', os.path.join(w, 'client', 'DB'), '--flat')
        run(py, '-I', unpack, 'extract', idx('ClientData'), 'UI/Icon/**', os.path.join(w, 'client'))
        run(py, '-I', unpack, 'extract', idx('ClientData'), 'UI/Assets/Docs/Sprites/*.xml', os.path.join(w, 'client'))
    if not os.path.isdir(os.path.join(w, 'client', 'UI', 'Maps')):
        run(py, '-I', unpack, 'extract', idx('ClientData'), 'UI/Maps/**', os.path.join(w, 'client'))
    if not os.path.isdir(os.path.join(w, 'client', 'Art', 'Character')):
        run(py, '-I', unpack, 'extract', idx('ClientData'), 'Art/Character/**', os.path.join(w, 'client'))
        run(py, '-I', unpack, 'extract', idx('ClientData'), 'Art/Dev/DyeColor_*_Ramp.tex', os.path.join(w, 'client'))
    if not os.path.isdir(os.path.join(w, 'lang')):
        run(py, '-I', unpack, 'extract', idx('ClientDataEN'), 'en-US.bin', os.path.join(w, 'lang'), '--flat')
        run(py, '-I', unpack, 'extract', idx('ClientDataDE'), 'de-DE.bin', os.path.join(w, 'lang'), '--flat')
        if os.path.exists(idx('ClientDataFR')):
            run(py, '-I', unpack, 'extract', idx('ClientDataFR'), 'fr-FR.bin', os.path.join(w, 'lang'), '--flat')
    if not os.path.isdir(os.path.join(w, 'DB-json')):
        run(py, '-I', tbl, '--batch', os.path.join(w, 'client', 'DB'), os.path.join(w, 'DB-json'))
    if not os.path.isdir(os.path.join(w, 'client', 'Art', 'Item', 'Armor')):
        # only the folders of the character-creation outfits (CharacterCreationArmorSet)
        for folder in creation_armor_folders(os.path.join(w, 'DB-json')):
            run(py, '-I', unpack, 'extract', idx('ClientData'), folder + '/*', os.path.join(w, 'client'))
    jh = os.path.join(w, 'jabbithole.sqlite')
    if a.fresh or not os.path.exists(jh):
        run(py, os.path.join(HERE, 'dump2sqlite.py'), a.jabbithole, jh)

    data = os.path.join(a.out, 'data')
    shutil.rmtree(data, ignore_errors=True)
    en, de, fr = (os.path.join(w, 'lang', f) for f in ('en-US.bin', 'de-DE.bin', 'fr-FR.bin'))
    # entries only the client knows (quests, achievements, titles ...), added to the SQLite file (repeatable)
    run(py, os.path.join(HERE, 'client_supplement.py'), '--db', jh, '--client-json', os.path.join(w, 'DB-json'), '--en', en, '--de', de)
    run(py, os.path.join(HERE, 'build_data.py'), '--jh', jh, '--en', en, '--de', de, '--fr', fr, '--client-json', os.path.join(w, 'DB-json'), '--out', data)
    run(py, os.path.join(HERE, 'build_customizer.py'), '--client-json', os.path.join(w, 'DB-json'), '--en', en, '--de', de, '--fr', fr,
        '--out', os.path.join(data, 'customizer.json'))
    # character equipper and rune sets (data/gear), LAS and AMP planner (data/las.json); before the icons, which
    # build_las adds ability icon names to
    run(py, os.path.join(HERE, 'build_gear.py'), '--client-json', os.path.join(w, 'DB-json'), '--en', en, '--de', de, '--fr', fr, '--data', data)
    run(py, os.path.join(HERE, 'build_las.py'), '--client-json', os.path.join(w, 'DB-json'), '--en', en, '--de', de, '--fr', fr, '--data', data,
        '--icons', os.path.join(a.out, 'icons.json'))
    # Bezgelor's boss fights for the creature pages (data/encounters), from the checkout's encounter scripts
    run(py, os.path.join(HERE, 'build_encounters.py'), '--bezgelor', a.bezgelor, '--data', data, '--jh', jh,
        '--client-json', os.path.join(w, 'DB-json'), '--en', en, '--de', de, '--fr', fr)
    # the game's credits (data/credits) and the voice actors on the creature pages, from UI/credits.xml per language
    run(py, os.path.join(HERE, 'build_credits.py'), '--client', a.client, '--unpack', unpack, '--work', w,
        '--client-json', os.path.join(w, 'DB-json'), '--en', en, '--de', de, '--fr', fr, '--data', data)
    run(py, os.path.join(HERE, 'build_icons.py'), '--client', os.path.join(w, 'client'), '--icons', os.path.join(a.out, 'icons.json'),
        '--out', os.path.join(a.out, 'icons'))
    run(py, os.path.join(HERE, 'build_maps.py'), '--client', os.path.join(w, 'client'), '--jh', jh,
        '--out', os.path.join(a.out, 'maps'))
    run(py, os.path.join(HERE, 'build_models.py'), '--client', os.path.join(w, 'client'), '--client-json', os.path.join(w, 'DB-json'),
        '--out', os.path.join(a.out, 'models'))
    # armor of all armor items for the equipper (read from the archive; repeat until it exits 0)
    while subprocess.call([py, os.path.join(HERE, 'build_models.py'), '--index', idx('ClientData'), '--unpack', unpack,
                           '--client-json', os.path.join(w, 'DB-json'), '--out', os.path.join(a.out, 'models'), '--gear', '--budget', '150']) == 3:
        pass
    run(py, os.path.join(HERE, 'build_objects.py'), '--index', idx('ClientData'), '--unpack', unpack,
        '--client-json', os.path.join(w, 'DB-json'), '--jh', jh, '--lang', os.path.join(w, 'lang'), '--out', os.path.join(a.out, 'objects'))
    run(py, os.path.join(HERE, 'build_tooltip.py'), '--index', idx('ClientData'), '--unpack', unpack, '--out', os.path.join(a.out, 'ui'))
    # small index files for the Datacube connector (mcp-worker/), needs objects/mountitems.json from build_objects
    run(py, os.path.join(HERE, 'build_mcp.py'), '--site', a.out)
    print('done:', data)


if __name__ == '__main__':
    main()
