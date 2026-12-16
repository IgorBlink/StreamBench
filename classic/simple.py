#!/usr/bin/env python3
"""Reference points that need no detector: python3 simple.py SPLIT_DIR OUT_ROOT [names...]
nothing, everything, perfect, perfect late by 100 / 250 / 500 ms, every second secret, all text."""
import glob, json, os, sys


def secrets(g, late=0, pad=4):
    ok = {i['id'] for i in g['items'] if i['type'] == 'secret'}; return [[t[1] + late, t[2] + late, t[3] - pad, t[4] - pad, t[5] + 2 * pad, t[6] + 2 * pad] for t in g['tracks'] if t[0] in ok]


WAYS = {'nothing': lambda g: [], 'everything': lambda g: [[0, g['frames'], 0, 0, g['width'], g['height']]], 'perfect': secrets, 'perfect-100ms-late': lambda g: secrets(g, g['fps'] // 10), 'perfect-250ms-late': lambda g: secrets(g, g['fps'] // 4), 'perfect-500ms-late': lambda g: secrets(g, g['fps'] // 2), 'half': lambda g: [m for m, t in zip(secrets(g), [t for t in g['tracks'] if g['items'][t[0]]['type'] == 'secret']) if t[0] % 2], 'all-text': lambda g: [[t[1], t[2], t[3] - 4, t[4] - 4, t[5] + 8, t[6] + 8] for t in g['tracks']]}
if __name__ == '__main__':
    for n in sys.argv[3:] or WAYS:
        os.makedirs(f'{sys.argv[2]}/{n}', exist_ok=True)
        for f in glob.glob(sys.argv[1] + '/*.json'): g = json.load(open(f)); json.dump({'masks': WAYS[n](g)}, open(f'{sys.argv[2]}/{n}/{g["id"]}.json', 'w'))
