#!/usr/bin/env python3
"""What a small wrapper around the detectors adds, worked out from results that measure.py already wrote.

    python3 wrap.py SPLIT_DIR RESULTS_ROOT NAME[+NAME...] [--buffer DELAY AHEAD HOLD] [--speed X] [--as NEW_NAME]

NAME+NAME              covers of several systems together. Their read times are added up, as if one ran after the other.
--buffer DELAY AHEAD HOLD   milliseconds, other than the 1000 250 250 of measure.py: how far behind the stream runs, how long before its
                       frame was read a cover can start, and how long it stays after the last read that asked for it.
--speed X              read times multiplied by X: the same system on a faster or slower machine, or with a busy one undone.
With one NAME and no options it works the live results out again from the stored reads."""
import argparse, glob, json, os
import measure


def reads(root, name, sid):
    t = json.load(open(f'{root}/{name}/{sid}.time.json')); B = {}
    for a, b, *q in json.load(open(f'{root}/{name}/{sid}.json'))['masks']: B.setdefault(a, []).append(q)
    return t, B


if __name__ == '__main__':
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); P.add_argument('split'); P.add_argument('root'); P.add_argument('names'); P.add_argument('--buffer', type=int, nargs=3, default=(1000, 250, 250)); P.add_argument('--speed', type=float, default=1.); P.add_argument('--as', dest='new'); A = P.parse_args()
    measure.DELAY, measure.AHEAD, measure.HOLD = A.buffer; names = A.names.split('+'); new = A.new or A.names
    for f in sorted(glob.glob(A.split + '/*.json')):
        sid = os.path.basename(f)[:-5]; X = [reads(A.root, n, sid) for n in names]; t = X[0][0]; F = [r[0] for r in t['reads']]
        assert all([r[0] for r in x[0]['reads']] == F for x in X), f'{sid}: the systems did not read the same frames'
        R = [(i, A.speed * sum(x[0]['reads'][k][1] for x in X), [q for x in X for q in x[1].get(i, [])]) for k, i in enumerate(F)]; measure.save(new, sid, R, t['frames'], t['fps'], A.root)
    print(new, 'done')
