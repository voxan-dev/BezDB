#!/usr/bin/env python3
"""Data for the character customizer page: races, customization labels and the values each
race and gender can choose, from the client tables.

python3 build_customizer.py --client-json DB-json --en en-US.bin --de de-DE.bin --out out/data/customizer.json
"""
import argparse, collections, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wslang  # noqa: E402
from build_data import tidy  # noqa: E402


def rows(client, name):
    d = json.load(open(os.path.join(client, name + '.json'), encoding='utf-8'))
    return next(iter(d.values()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--client-json', required=True)
    ap.add_argument('--en', required=True)
    ap.add_argument('--de', required=True)
    ap.add_argument('--fr', help='fr-FR.bin (optional)')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    en, de = wslang.read(a.en), wslang.read(a.de)
    fr = wslang.read(a.fr) if a.fr and os.path.exists(a.fr) else {}
    name = lambda tid: {'n': tidy(en.get(tid)), 'nd': tidy(de.get(tid)), 'nf': tidy(fr.get(tid))} if tid else None  # noqa: E731

    labels = {r['ID']: dict(name(r['localizedTextId']), faction=r['faction2Id'], order=r['displayIndex'])
              for r in rows(a.client_json, 'CharacterCustomizationLabel')}

    # playable race/gender/faction combinations from character creation
    combos = collections.defaultdict(set)
    for r in rows(a.client_json, 'CharacterCreation'):
        if r['raceId'] and r['factionId'] in (166, 167):
            combos[r['raceId']].add((r['sex'], r['factionId']))
    races = {}
    for r in rows(a.client_json, 'Race'):
        if r['ID'] in combos:
            races[r['ID']] = {'male': name(r['localizedTextId']), 'female': name(r.get('localizedTextIdNameFemale')) or name(r['localizedTextId']),
                              'combos': sorted(combos[r['ID']])}

    # values per (race, gender, label); rows with raceId 0 apply to every race
    opts = collections.defaultdict(set)
    for r in rows(a.client_json, 'CharacterCustomization'):
        if r['flags'] & 1:  # NPC-only looks (Dregg, Brother Calidor, red-crystal Granok, ...)
            continue
        for i in ('00', '01'):
            lab, val = r['characterCustomizationLabelId' + i], r['value' + i]
            if lab and val is not None:
                opts[(r['raceId'], r['gender'], lab)].add(val)
    options = collections.defaultdict(dict)
    for (race, gender, lab), vals in opts.items():
        if race in races:
            options[f'{race}-{gender}'][lab] = sorted(vals)

    cost = collections.defaultdict(dict)
    for r in rows(a.client_json, 'CharacterCustomizationSelection'):
        cost[r['characterCustomizationLabelId']][r['value']] = r['cost']

    # face sliders (bone parameters) per race and gender, in code order
    params = {r['ID']: name(r['localizedTextId']) for r in rows(a.client_json, 'CustomizationParameter')}
    sliders = collections.defaultdict(list)
    for r in sorted(rows(a.client_json, 'CustomizationParameterMap'), key=lambda r: (r['raceId'], r['genderEnum'], r['dataOrder'])):
        sliders[f"{r['raceId']}-{r['genderEnum']}"].append({'bone': r['modelBoneId'], 'pid': r['customizationParameterId'], 'param': params.get(r['customizationParameterId']), 'order': r['dataOrder']})

    out = {'races': races, 'labels': labels, 'options': options, 'sliders': sliders,
           'factions': {166: {'n': 'Dominion', 'nd': 'Dominion', 'nf': 'Dominion'}, 167: {'n': 'Exile', 'nd': 'Verbannte', 'nf': 'Exilés'}}}
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print('customizer:', len(races), 'races', len(labels), 'labels', sum(len(v) for v in options.values()), 'option sets')


if __name__ == '__main__':
    main()
