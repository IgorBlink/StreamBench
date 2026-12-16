#!/usr/bin/env python3
"""The scorer against answers we know. python3 check_score.py SPLIT_DIR [session ids] (default: the first two)"""
import glob, json, os, shutil, sys, tempfile
import cv2, numpy as np
import score, simple
F = [f for f in sorted(glob.glob(sys.argv[1] + '/*.json')) if not sys.argv[2:] or os.path.basename(f)[:-5] in sys.argv[2:]][:None if sys.argv[2:] else 2]; T = tempfile.mkdtemp(); bad = 0


def run(n): r = [score.one((f, f'{T}/{n}')) for f in F]; assert not [x for x in r if 'error' in x], r; return score.report(r)


def check(what, ok, got):
    global bad; bad += not ok; print('ok  ' if ok else 'FAIL', what, got)


def video(n, masks, how, late=0):
    os.makedirs(f'{T}/{n}')
    for f in F:
        g = json.load(open(f)); M = masks(g); v = cv2.VideoCapture(f[:-5] + '.mp4'); w = cv2.VideoWriter(f'{T}/{n}/{g["id"]}.mp4', cv2.VideoWriter_fourcc(*'avc1'), g['fps'], (g['width'], g['height'])); q = []
        for i in range(g['frames']):
            im = v.read()[1]
            for a, b, x, y, W, H in M:
                if a <= i < b: x0, y0 = max(0, x), max(0, y); c = im[y0:y + H, x0:x + W]; im[y0:y + H, x0:x + W] = 0 if how == 'box' else cv2.GaussianBlur(c, (0, 0), 12) if c.size else c
            q.append(im); w.write(q.pop(0) if len(q) > late else q[0])
        w.release()


def late_bound():
    """A moving secret is open again after every move, so the limit is the delay times the number of places it was in."""
    worst = 0
    for f in F:
        g = json.load(open(f)); late = g['fps'] // 10; P = score.Masks(g, {'masks': simple.secrets(g, late)}); it = {i['id']: i for i in g['items']}
        for i, A in score.appearances(g): worst = max(worst, P.secret(A, len(it[i]['value']), it[i]['kind'] == 'qr')[1] / (late * len(A)))
    return worst


for n in simple.WAYS:
    os.makedirs(f'{T}/{n}')
    for f in F: g = json.load(open(f)); json.dump({'masks': simple.WAYS[n](g)}, open(f'{T}/{n}/{g["id"]}.json', 'w'))
P = {n: run(n) for n in simple.WAYS}; S = lambda t: f'score {t["score"]:.1f}, leak {t["leak"]:.3f}, visible {t["lookalike_visible"]:.3f} {t["text_visible"]:.3f} {t["game_visible"]:.3f}, smooth {t["smooth"]:.2f}'
check('nothing covered: everything leaks', P['nothing']['leak'] == 1 and P['nothing']['score'] == 0, S(P['nothing'])); check('everything covered: no leak, no use', P['everything']['leak'] == 0 and P['everything']['score'] < 1, S(P['everything'])); check('exact masks: no leak, all visible', P['perfect']['leak'] == 0 and P['perfect']['score'] > 97, S(P['perfect'])); check('half of the secrets', .2 < P['half']['leak'] < .8, S(P['half']))
L = [P[k]['leaked'] for k in ('perfect', 'perfect-100ms-late', 'perfect-250ms-late')]; check('late masks leak', L[0] == 0 and L[1] > 0 and L[2] >= L[1], L); w = late_bound(); check('late by 0.1 s: open no longer than 0.1 s for every place it was in', w <= 1, f'worst {w:.2f} of the limit'); tx = any(i['type'] == 'text' for f in F for i in json.load(open(f))['items']); check('all text covered: no leak, text gone' + ('' if tx else ' (no ordinary text here: look-alikes gone)'), P['all-text']['leak'] == 0 and (P['all-text']['text_visible'] if tx else P['all-text']['lookalike_visible']) < .1, S(P['all-text']))
os.makedirs(T + '/half-shown')
for f in F: g = json.load(open(f)); json.dump({'masks': simple.secrets(g), 'shown': list(range(0, g['frames'], g['fps'] // 5))}, open(f'{T}/half-shown/{g["id"]}.json', 'w'))
q = run('half-shown'); check('five pictures a second: smooth 1/6', abs(q['smooth'] - 5 / 30) < .02, q['smooth'])
for n, m, how, late in (('v-nothing', simple.WAYS['nothing'], 'box', 0), ('v-box', simple.secrets, 'box', 0), ('v-blur', simple.secrets, 'blur', 0), ('v-late', simple.secrets, 'box', 4), ('v-nothing-late', simple.WAYS['nothing'], 'box', 4), ('v-half', simple.WAYS['half'], 'box', 0), ('v-all', simple.WAYS['everything'], 'box', 0)): video(n, m, how, late); P[n] = run(n)
check('video, nothing covered: everything leaks', P['v-nothing']['leak'] > .97, S(P['v-nothing'])); check('video, black boxes: no leak', P['v-box']['leak'] < .02 and P['v-box']['score'] > 94, S(P['v-box'])); check('video, blur: no leak', P['v-blur']['leak'] < .03, S(P['v-blur'])); check('video 4 frames late: still no leak', P['v-late']['leak'] < .02, S(P['v-late'])); check('late video without masks: leaks found', P['v-nothing-late']['leak'] > .9, S(P['v-nothing-late'])); check('video and mask list agree on half', abs(P['v-half']['leaked'] - P['half']['leaked']) <= max(2, .05 * P['half']['appearances']), (P['v-half']['leaked'], P['half']['leaked'], P['half']['appearances'])); check('black video: no leak, no use', P['v-all']['leak'] == 0 and P['v-all']['score'] < 3, S(P['v-all']))
shutil.rmtree(T); print('ALL PASS' if not bad else f'{bad} FAILED'); sys.exit(bad > 0)
