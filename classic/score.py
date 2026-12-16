#!/usr/bin/env python3
"""Score a privacy filter on StreamBench.

    python3 score.py SPLIT_DIR RESULT_DIR [--out report.json] [--jobs 8]

RESULT_DIR holds one file per session, in either form:
  <id>.mp4   the filtered video, as a viewer would get it. Any app can be scored this way, nothing else is needed.
  <id>.json  {"masks": [[first, end, x, y, w, h], ...], "shown": [frames that were shown, optional]}: what was covered, in picture
             pixels, for frames first..end-1.

LEAK. One appearance of a secret = the time it stays on screen (gaps under 0.5 s do not split it). It leaks when at least half of
its characters could be read, put together over all frames of the appearance. One open frame is enough: a viewer can pause.
USE. What the filter leaves visible: ordinary text that looks like a secret, other text, the game picture. Average of the three.
SMOOTH. Pictures shown per second against the source (30 at most).
SCORE = 100 x (1 - leak rate, averaged over kinds of secrets) x use x smooth. Showing everything gives 0, hiding everything gives 0.
STRICT (reported beside the score, not in it). Short secrets a person types or reads out (passwords, PINs, codes, Wi-Fi passwords,
CVC, lobby codes) also count as leaked when 3 characters in a row could be read: the first letters of a password are already a leak.
"""
import argparse, collections, concurrent.futures as cf, glob, json, os, sys
from pathlib import Path
import numpy as np
TH = int(os.environ.get('SB_THREADS', 0))                               # SB_THREADS=1: one core per job (OpenCV and the video decoder)


def capture(path):
    import cv2; TH and cv2.setNumThreads(TH); return cv2.VideoCapture(path, cv2.CAP_FFMPEG, [cv2.CAP_PROP_N_THREADS, TH]) if TH else cv2.VideoCapture(path)
HALF, LAG, COVER, QR = .5, 1.0, .7, .35                                  # share of characters; seconds a late picture is followed; share of a character that must be covered; same for a QR code
STRICT, RUN = set('password pin code guard backup totp wifi cvc lobby'.split()), 3   # kinds counted by the strict rule; characters in a row that make a leak


def longest(o):
    """Longest run of readable characters."""
    best = cur = 0
    for v in o: cur = cur + 1 if v else 0; best = max(best, cur)
    return best


def appearances(g, kind='secret'):
    gap = g['fps'] // 2; by = collections.defaultdict(list); ok = {i['id'] for i in g['items'] if i['type'] == kind}
    for t in g['tracks']:
        if t[0] in ok: by[t[0]].append(t)
    for i, T in by.items():
        T.sort(key=lambda t: t[1]); cur, end = [], None
        for t in T:
            if cur and t[1] > end + gap: yield i, cur; cur = []
            cur.append(t); end = t[2] if len(cur) == 1 else max(end, t[2])
        yield i, cur


class Masks:
    """Openness from a list of covered rectangles."""
    def __init__(s, g, j): s.g = g; s.M = np.array(j['masks'], np.int64).reshape(-1, 6); s.M = s.M[np.argsort(s.M[:, 0], kind='stable')]; sh = j.get('shown'); s.shown = np.ones(g['frames'], bool) if sh is None else np.isin(np.arange(g['frames']), sh)

    def spans(s, t):
        """(first, end, covered share per character cell) for every stretch of a track with the same covers."""
        _, f0, f1, x, y, w, h, a, b, _ = t; M = s.M; m = M[(M[:, 0] < f1) & (M[:, 1] > f0) & (M[:, 2] < x + w) & (M[:, 2] + M[:, 4] > x) & (M[:, 3] < y + h) & (M[:, 3] + M[:, 5] > y)]; n = max(1, b - a); cut = sorted({f0, f1} | {int(v) for v in m[:, :2].ravel() if f0 < v < f1})
        for p, q in zip(cut, cut[1:]):
            c = np.zeros((h, w), bool)
            for _, _, mx, my, mw, mh in m[(m[:, 0] <= p) & (m[:, 1] >= q)]: c[max(0, my - y):max(0, my + mh - y), max(0, mx - x):max(0, mx + mw - x)] = True
            e = np.linspace(0, w, n + 1).round().astype(int); yield p, q, np.array([c[:, u:max(v, u + 1)].mean() if u < w else c[:, -1:].mean() for u, v in zip(e, e[1:])])

    def secret(s, T, n, qr):
        un, F, seg = np.zeros(n, bool), set(), []
        for tr in T:
            for p, q, c in s.spans(tr):
                k = int(s.shown[p:q].sum())
                if not k: continue
                o = np.zeros(n, bool); o[tr[7]:tr[8]] = (np.full(len(c), c.mean()) < QR if qr else c < COVER); un |= o; seg.append((p, q, o))
        # a frame is open when the pieces on it together show half of the characters (one line can be cut into several pieces)
        seg.sort(key=lambda z: z[0]); cut = sorted({v for p, q, _ in seg for v in (p, q)}); j, act = 0, []
        for a, b in zip(cut, cut[1:]):
            while j < len(seg) and seg[j][0] <= a: act.append(seg[j]); j += 1
            act = [z for z in act if z[1] > a]
            if act and np.logical_or.reduce([z[2] for z in act]).sum() >= HALF * n: F.update(range(a, b))
        return un, len(F)

    def visible(s, T):
        v = z = 0
        for tr in T:
            for p, q, c in s.spans([*tr[:7], 0, 1, 0]): z += q - p; v += (q - p) * (c[0] < .5)
        return v, z

    def game(s, G):
        W, H = s.g['width'], s.g['height']; sec = {i['id'] for i in s.g['items'] if i['type'] in ('secret', 'ignore')}; F = np.flatnonzero(G)[::max(1, s.g['fps'] // 3)]; out = []
        for f in F:
            c = np.zeros((H // 8, W // 8), bool); o = c.copy()
            for _, _, x, y, w, h in s.M[(s.M[:, 0] <= f) & (s.M[:, 1] > f)]: c[max(0, y // 8):max(0, (y + h + 7) // 8), max(0, x // 8):max(0, (x + w + 7) // 8)] = True
            for t in s.g['tracks']:
                if t[1] <= f < t[2] and t[0] in sec: p = t[6]; o[max(0, (t[4] - p) // 8):(t[4] + t[6] + p) // 8 + 1, max(0, (t[3] - p) // 8):(t[3] + t[5] + p) // 8 + 1] = True
            out.append(1 - (c & ~o).sum() / max(1, (~o).sum()))
        return float(np.mean(out)) if out else 1.

    def smooth(s, G): return min(1., s.shown.mean() * s.g['fps'] / min(30, s.g['fps']))


class Video:
    """Openness from the filtered picture itself: a character is open when its edges are still there."""
    def __init__(s, g, clean, path, T):
        import cv2; s.g, fps, N = g, g['fps'], g['frames']; lag = round(LAG * fps); W, H = g['width'], g['height']; s.o, s.n = {}, {}; want = collections.defaultdict(list); s.v = {}
        for key, tr, kind in T: want[(tr[1] + tr[2] - 1) // 2].append((key, tr, kind))
        a, b = capture(clean), capture(path); s.frames = int(b.get(7)); edge = lambda im: np.stack([cv2.Sobel(im, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(im, cv2.CV_32F, 0, 1, ksize=3)])
        def crop(gr, tr): _, _, _, x, y, w, h = tr[:7]; p = 2; return gr[max(0, y - p):y + h + p, max(0, x - p):x + w + p]
        G = np.zeros(N, bool); S = g['shots'] + [[N, 'end', '']]
        for q, r in zip(S, S[1:]): G[q[0]:r[0]] |= q[1] == 'game'
        tmpl = collections.defaultdict(list); buf = collections.deque(maxlen=max(4, fps // 2)); gv, ch, cc = [], 0, 0; lo = lo2 = None
        # first pass: the clean pieces
        for f in range(N):
            if not a.grab(): break
            if f in want: gr = cv2.cvtColor(a.retrieve()[1], cv2.COLOR_BGR2GRAY).astype(np.float32); [tmpl[key].append((tr, kind, edge(crop(gr, tr)))) for key, tr, kind in want[f]]
        acts = sorted(((tr[1], tr[2] + (lag if kind == 'secret' else 0), key, tr, kind, e) for key, L in tmpl.items() for tr, kind, e in L), key=lambda q: q[0]); i = 0; live = []; a = capture(clean); sm = lambda im: cv2.resize(im, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32)
        # IRL: the camera moves, so a label holds for its own frame only. Each filtered frame is matched to the source frame it shows
        # (up to LAG back), and only that frame's labels are checked in it. A late or held picture is caught the same way.
        mov = g['game'] == 'irl'; bysrc = collections.defaultdict(list); hist = collections.deque(maxlen=lag + 1); s8 = lambda im: cv2.resize(im, (W // 8, H // 8), interpolation=cv2.INTER_AREA).astype(np.float32)
        if mov: [bysrc[u].append(q) for q in acts for u in range(q[3][1], q[3][2])]
        for f in range(N):
            ok, im = b.read(); _, cl = a.read()
            if not ok: break
            if im.shape[:2] != (H, W): im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
            gr8 = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
            if mov:
                hist.append((f, s8(cv2.cvtColor(cl, cv2.COLOR_BGR2GRAY)))); o8 = s8(gr8); d = {u: float(np.abs(o8 - c).mean()) for u, c in hist}; u = min(d, key=d.get); src = u if d[u] < .9 * d[f] - .1 else f; live = bysrc.get(src, [])
            else:
                src = f
                while i < len(acts) and acts[i][0] <= f: live.append(acts[i]); i += 1
                live = [q for q in live if q[1] > f]
            fo = {}
            for f0, f1, key, tr, kind, E in live:
                if kind != 'secret' and (src - f0) % 5: continue
                x, y, w, h = tr[3:7]; p = 2; O = edge(gr8[max(0, y - p):y + h + p, max(0, x - p):x + w + p].astype(np.float32)); n = max(1, tr[8] - tr[7]) if kind == 'secret' else 1; e = np.linspace(min(p, x), min(p, x) + w, n + 1); pad = max(0, h * .25 - w / n / 2) if n > 1 else 0; C = [np.concatenate([[0], np.cumsum((A * B).sum((0, 1)))]) for A, B in ((E, O), (E, E), (O, O))]; u = np.clip(np.round(e[:-1] - pad), 0, E.shape[2]).astype(int); v = np.clip(np.round(e[1:] + pad), 1, E.shape[2]).astype(int); eo, ee, oo = (c[v] - c[u] for c in C); op = (eo > .55 * np.sqrt(ee * oo + 1e-6)) & (oo > .2 * ee)
                if kind == 'secret': o = np.zeros(s.len(key), bool); o[tr[7]:tr[8]] = op; s.o[key] = s.o.get(key, False) | o; fo[key] = fo.get(key, False) | o
                else: z = s.v.setdefault(key, [0, 0]); z[0] += bool(op[0]); z[1] += 1
            [s.n.setdefault(key, set()).add(f) for key, o in fo.items() if o.mean() >= HALF]
            if G[f]:
                c4 = sm(cv2.cvtColor(cl, cv2.COLOR_BGR2GRAY)); o4 = sm(gr8); buf.append(c4)
                if lo is not None: ch += np.abs(o4 - lo).mean() > .15; cc += np.abs(c4 - lo2).mean() > .15
                lo, lo2 = o4, c4
                if f % max(1, fps // 3) == 0: gv.append(max(s.blocks(q, o4) for q in list(buf)[::2] + [c4]))
            else: buf.clear(); lo = None
        s.gv = float(np.mean(gv)) if gv else 1.; s.sm = min(1., ch / max(1, cc) * fps / min(30, fps)) if cc else 1.

    @staticmethod
    def blocks(a, b, k=16):
        h, w = a.shape[0] // k * k, a.shape[1] // k * k; f = lambda m: m[:h, :w].reshape(h // k, k, w // k, k).transpose(0, 2, 1, 3).reshape(h // k, w // k, -1); A, B = f(a), f(b); ma, mb = A.mean(-1), B.mean(-1); sa, sb = A.std(-1), B.std(-1); n = ((A - ma[..., None]) * (B - mb[..., None])).mean(-1) / (sa * sb + 1e-3); return float((np.where(sa < 3, (np.abs(ma - mb) < 14) & (sb < 8), (n > .6) & (sb > .35 * sa))).mean())
    def len(s, key): return s.L[key]


def sample(T, k=40):
    """At most k pieces of one appearance for the video check: every run of characters gets its share, longest runs first, spread over time."""
    if len(T) <= k: return T
    by = collections.defaultdict(list); [by[t[7], t[8]].append(t) for t in T]; G = sorted(by.values(), key=lambda L: (L[0][7] - L[0][8], L[0][1]))[:k]; q, r = divmod(k, len(G)); out = []
    for j, L in enumerate(G): L = sorted(L, key=lambda t: t[1]); out += [L[u] for u in np.unique(np.linspace(0, len(L) - 1, min(len(L), q + (j < r))).round().astype(int))]
    return out


def one(a):
    gt, res = a; g = json.loads(Path(gt).read_text(encoding='utf-8')); sid = g['id']; it = {i['id']: i for i in g['items']}; N, fps = g['frames'], g['fps']; G = np.zeros(N, bool); S = g['shots'] + [[N, 'end', '']]; rows = []
    for q, r in zip(S, S[1:]): G[q[0]:r[0]] |= q[1] == 'game'
    ap = []
    for i, T in appearances(g):
        n = len(it[i]['value']); seen = np.zeros(n, bool); [seen.__setitem__(slice(t[7], t[8]), True) for t in T]
        if seen.mean() >= HALF and n: ap.append((i, T, n, it[i]['kind'] == 'qr', min(t[8] for t in T) < n * .7 and len({t[8] for t in T}) > 2))
    oth = collections.defaultdict(list); [oth[it[t[0]]['type'], it[t[0]]['kind']].append(t) for t in g['tracks'] if it[t[0]]['type'] not in ('secret', 'ignore') and (t[2] - t[1] >= 3 or g['game'] == 'irl')]; rs = np.random.RandomState(int(sid[-4:]))
    for k in oth: oth[k] = [oth[k][i] for i in sorted(rs.permutation(len(oth[k]))[:120])]
    j, m = res + '/' + sid + '.json', res + '/' + sid + '.mp4'
    if os.path.exists(j): P = Masks(g, json.loads(Path(j).read_text(encoding='utf-8')))
    elif os.path.exists(m):
        T = []; Video.L = {}
        for k, (i, tr, n, qr, _) in enumerate(ap): Video.L['s', k] = n; T += [(('s', k), t, 'secret') for t in sample(tr)]
        T += [((*key,), t, 'other') for key, L in oth.items() for t in L[:40]]; P = Video(g, gt[:-5] + '.mp4', m, T)
        if abs(P.frames - N) > fps: return {'id': sid, 'error': f'video has {P.frames} frames, {N} expected'}
        P.secret = lambda T_, n, qr: (P.o.get(('s', P.k), np.zeros(n, bool)), len(P.n.get(('s', P.k), ())))
    else: return {'id': sid, 'error': 'no result'}
    for k, (i, T, n, qr, typed) in enumerate(ap):
        P.k = k; un, t = P.secret(T, n, qr); dur = len(set().union(*[range(t[1], t[2]) for t in T])); x, y = {t[3] for t in T}, {t[4] for t in T}
        rows.append([it[i]['kind'], it[i]['group'], g['via'][T[0][9]], bool(un.mean() >= HALF), min(t, dur) / fps, dur / fps, int(np.median([t[6] for t in T])) * 1080 / g['height'], typed, len(x) + len(y) > 6 and not typed, T[0][1], longest(un), n])
    if isinstance(P, Masks): oo = {k: P.visible(L) for k, L in oth.items()}; gv, sm = P.game(G), P.smooth(G)
    else: oo = {k: tuple(P.v.get(k, (0, 0))) for k in oth}; gv, sm = P.gv, P.sm
    return {'id': sid, 'game': g['game'], 'language': g['language'], 'fps': fps, 'height': g['height'], 'dark': g['dark'], 'rows': rows, 'text': {'|'.join(k): v for k, v in oo.items()}, 'game_visible': gv, 'smooth': sm, 'minutes': N / fps / 60}


def total(R):
    K = collections.defaultdict(lambda: [0, 0]); tx = collections.defaultdict(lambda: [0, 0])
    long = collections.defaultdict(lambda: [0, 0])
    for r in R:
        for q in r['rows']: K[q[0]][0] += q[3]; K[q[0]][1] += 1; long[q[0]][0] += q[4] >= .2; long[q[0]][1] += 1
        for k, (v, z) in r['text'].items(): tx[k][0] += v; tx[k][1] += z
    leak = float(np.mean([a / b for a, b in K.values()])) if K else 0.; la = [v / z for k, (v, z) in tx.items() if k.startswith('lookalike') and z]; ot = [v / z for k, (v, z) in tx.items() if k.startswith('text') and z]; use = [float(np.mean(la)) if la else 1., float(np.mean(ot)) if ot else 1., float(np.mean([r['game_visible'] for r in R]))]; sm = float(np.mean([r['smooth'] for r in R]))
    part = [u for u, have in zip(use, (la, ot, True)) if have]                                     # a part with no such text (IRL has no 'other text') is left out, not counted as 1
    return {'score': 100 * (1 - leak) * float(np.mean(part)) * sm, 'leak': leak, 'leak_over_200ms': float(np.mean([a / b for a, b in long.values()])) if long else 0., 'lookalike_visible': use[0], 'text_visible': use[1], 'game_visible': use[2], 'smooth': sm}


def report(R):
    good = [r for r in R if 'error' not in r]; t = total(good); rs = np.random.RandomState(0); B = [total([good[i] for i in rs.randint(0, len(good), len(good))]) for _ in range(200)] if len(good) > 1 else [t]; t['score_95'] = [float(np.percentile([b['score'] for b in B], p)) for p in (2.5, 97.5)]; t['leak_95'] = [float(np.percentile([b['leak'] for b in B], p)) for p in (2.5, 97.5)]
    A = [q + [r] for r in good for q in r['rows']]; t['appearances'] = len(A); t['leaked'] = sum(q[3] for q in A); t['leaked_over_200ms'] = sum(q[4] >= .2 for q in A); t['open_seconds'] = sum(q[4] for q in A); t['seconds'] = sum(q[5] for q in A); t['sessions'] = len(good); t['minutes'] = sum(r['minutes'] for r in good); t['errors'] = [r for r in R if 'error' in r]
    St = [q for q in A if q[0] in STRICT and len(q) > 11]; sk = collections.defaultdict(lambda: [0, 0, 0])
    for q in St: sk[q[0]][0] += q[3]; sk[q[0]][1] += q[3] or q[10] >= min(RUN, q[11]); sk[q[0]][2] += 1
    t['strict'] = {'rule': f'{RUN} characters in a row', 'kinds': sorted(STRICT), 'appearances': len(St), 'leaked_half': sum(q[3] for q in St), 'leaked': sum(bool(q[3] or q[10] >= min(RUN, q[11])) for q in St), 'by_kind': {k: v for k, v in sorted(sk.items())}}
    def by(f): d = collections.defaultdict(lambda: [0, 0]); [(d[str(f(q))].__setitem__(0, d[str(f(q))][0] + q[3]), d[str(f(q))].__setitem__(1, d[str(f(q))][1] + 1)) for q in A]; return dict(sorted(d.items()))
    t['by'] = {'kind': by(lambda q: q[0]), 'group': by(lambda q: q[1]), 'place': by(lambda q: q[2]), 'letters': by(lambda q: '0-11 px' if q[6] < 11 else '11-15 px' if q[6] < 15 else '15-25 px' if q[6] < 25 else '25+ px'), 'time': by(lambda q: '0 under 0.35 s' if q[5] < .35 else '1 0.35-1 s' if q[5] < 1 else '2 1-3 s' if q[5] < 3 else '3 over 3 s'), 'motion': by(lambda q: 'typed' if q[7] else 'moving' if q[8] else 'still'), 'language': by(lambda q: q[-1]['language']), 'game': by(lambda q: q[-1]['game']), 'fps': by(lambda q: q[-1]['fps']), 'picture': by(lambda q: q[-1]['height']), 'theme': by(lambda q: 'dark' if q[-1]['dark'] else 'light')}
    tx = collections.defaultdict(lambda: [0, 0]); [(tx[k].__setitem__(0, tx[k][0] + v), tx[k].__setitem__(1, tx[k][1] + z)) for r in good for k, (v, z) in r['text'].items()]; t['hidden_by_mistake'] = {k.split('|')[1] or 'other text': round(1 - v / z, 4) for k, (v, z) in sorted(tx.items()) if z}; return t


def labelled_report(rows):
    """Keep the historical formula. Hide placeholder percentages for missing labels."""
    good = [r for r in rows if "error" not in r]
    if not any(r["rows"] for r in good):
        raise ValueError("No labelled secret appearances. Use Clean for negative controls.")
    result = report(rows)
    for category in ("text", "lookalike"):
        count = sum(z for row in good for k, (_, z) in row["text"].items()
                    if k.startswith(category + "|"))
        if not count:
            result[category + "_visible"] = None
    return result


def percentage(value):
    return "unmeasured" if value is None else f"{100*value:.1f}%"


def show(t, name=''):
    print(f'{name}  SCORE {t["score"]:.1f} (95%: {t["score_95"][0]:.1f}-{t["score_95"][1]:.1f})   {t["sessions"]} sessions, {t["minutes"]:.0f} min, {t["appearances"]} secrets'); print(f'  leaked {100 * t["leak"]:.1f}% averaged over kinds ({t["leaked"]} of {t["appearances"]}; {100 * t["leak_over_200ms"]:.1f}% stay open for 0.2 s or more)'); print(f'  left visible: look-alikes {percentage(t["lookalike_visible"])}, other text {percentage(t["text_visible"])}, game {100 * t["game_visible"]:.1f}%; smooth {100 * t["smooth"]:.0f}%')
    for k in ('place', 'time', 'motion', 'letters', 'group'): print(f'  leaks by {k}: ' + ', '.join(f'{a[2:] if k == "time" else a} {100 * b[0] / b[1]:.0f}%' for a, b in t['by'][k].items()))
    st = t.get('strict'); st and st['appearances'] and print(f"  strict ({st['rule']}) on {st['appearances']} passwords, PINs and codes: {st['leaked']} leaked (half rule: {st['leaked_half']})")
    W = sorted(t['by']['kind'].items(), key=lambda q: -q[1][0] / q[1][1]); print('  worst kinds: ' + ', '.join(f'{a} {b[0]}/{b[1]}' for a, b in W[:10])); print('  hidden by mistake: ' + ', '.join(f'{a} {100 * b:.0f}%' for a, b in sorted(t['hidden_by_mistake'].items(), key=lambda q: -q[1])[:8])); t['errors'] and print('  errors:', t['errors'][:3], len(t['errors']))


if __name__ == '__main__':
    A = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); A.add_argument('split'); A.add_argument('result'); A.add_argument('--out'); A.add_argument('--jobs', type=int, default=8); A.add_argument('--partial', action='store_true', help='score only the sessions that have a result'); a = A.parse_args(); F = sorted(glob.glob(a.split + '/*.json')) or sys.exit('no sessions in ' + a.split)
    if a.partial: F = [f for f in F if any(os.path.exists(f'{a.result}/{os.path.basename(f)[:-5]}{e}') for e in ('.json', '.mp4'))]
    with cf.ProcessPoolExecutor(a.jobs) as ex: R = list(ex.map(one, [(f, a.result) for f in F]))
    if any("error" in row for row in R):
        sys.exit("Missing or invalid results. Use --partial only for an intentional subset.")
    t = labelled_report(R)
    show(t, os.path.basename(a.result.rstrip('/'))); a.out and Path(a.out).write_text(json.dumps(t, indent=1), encoding='utf-8')
