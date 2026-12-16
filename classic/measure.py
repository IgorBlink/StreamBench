#!/usr/bin/env python3
"""Measure any screen filter on StreamBench: what it misses, how fast it reads, and what a live stream would show.

    python3 measure.py SYSTEM SPLIT_DIR OUT_DIR [--fps 30] [--part I/N] [--sessions ID ...] [options of the system]

SYSTEM is the path of your own adapter, a Python file with a class System(argv) that has
    name              a short name for the result folders
    reset(w, h, fps)  called before each session
    read(frame)       frame: H x W x 3 BGR uint8 -> [[x, y, w, h], ...], the rectangles to cover on that frame
    close()           optional
argv holds the options this runner does not know, so an adapter takes its own (`--weights`, a threshold). `lost`, seconds, may be set in
read(): time that a fault outside the system took, which is not counted.

The runner reads every frame that changed, at most --fps a second (a frame where no pixel moved by 40 of 255 or more keeps the last
answer), times every read and writes four results per session:
    OUT_DIR/<name>/<id>.json            every changed frame is read before it is shown: what the model misses, whatever its speed
    OUT_DIR/<name>-live-show/<id>.json  live, frames go out at once and a cover arrives when its read ends
    OUT_DIR/<name>-live-wait/<id>.json  live, a frame waits for its read; frames that come while the reader is busy are dropped
    OUT_DIR/<name>-live-buffer/<id>.json  live, the stream runs one second behind (DELAY) and shows every frame: a cover starts up to 0.25 s
                                        before its frame was read (AHEAD) if the read ended in time, and stays 0.25 s longer (HOLD)
    OUT_DIR/<name>/<id>.time.json       the time of every read, and the delay of the stream that waits
In the live runs one read goes at a time and always takes the newest frame. They use the read times measured on this machine, so run
one part at a time and nothing heavy beside it. Score with python3 score.py SPLIT_DIR OUT_DIR/NAME"""
import argparse, glob, importlib.util, json, os, sys, time
import cv2, numpy as np
MOVED = 40
DELAY, AHEAD, HOLD = 1000, 250, 250  # milliseconds


def load(name, argv):
    path = os.path.abspath(name)
    spec = importlib.util.spec_from_file_location('adapter', path)
    mod = importlib.util.module_from_spec(spec); sys.path.insert(0, os.path.dirname(os.path.abspath(path))); spec.loader.exec_module(mod); return mod.System(argv)


def read_all(system, video, max_fps=30):
    """Read changed frames and fail on an incomplete decode."""
    capture = cv2.VideoCapture(str(video))
    try:
        fps = round(capture.get(cv2.CAP_PROP_FPS))
        count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        if not capture.isOpened() or min(fps, count, max_fps) < 1:
            raise ValueError(f"Cannot read {video}")
        system.reset(int(capture.get(3)), int(capture.get(4)), fps)
        stride = max(1, round(fps / max_fps))
        reads, previous = [], None
        for i in range(count):
            if not capture.grab():
                raise ValueError(f"Truncated {video} at frame {i}")
            if i % stride:
                continue
            ok, frame = capture.retrieve()
            if not ok:
                raise ValueError(f"Cannot decode {video} at frame {i}")
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            if previous is not None and cv2.absdiff(gray, previous).max() < MOVED:
                continue
            if hasattr(system, "lost"):
                system.lost = 0.0
            start = time.perf_counter()
            boxes = system.read(frame)
            elapsed = time.perf_counter() - start - getattr(system, "lost", 0.0)
            rects = [list(map(int, box)) for box in boxes]
            if any(len(b) != 4 or min(b[2:]) <= 0 for b in rects):
                raise ValueError("Expected (x, y, positive width, positive height)")
            reads.append((i, 1000 * elapsed, rects))
            previous = gray
        return reads, count, fps
    finally:
        capture.release()


def masks(R, N, keep):
    """Boxes of read j stand from frame keep[j][0] to keep[j][1]."""
    return [[a, b, *box] for (a, b), (_, _, B) in zip(keep, R) if b > a for box in B]


def join(M):
    """The same covers with touching stretches of time made one."""
    R, out = {}, []
    for a, b, *q in M: R.setdefault(tuple(q), []).append([a, b])
    for q, L in R.items():
        L.sort(); u = [L[0]]
        for a, b in L[1:]:
            if a <= u[-1][1]: u[-1][1] = max(u[-1][1], b)
            else: u.append([a, b])
        out += [[a, b, *q] for a, b in u]
    return out


def live(R, N, fps):
    """One reader, newest frame first: which reads happen and when each one ends (ms)."""
    t = lambda f: 1000 * f / fps; free, j, done = 0., 0, []
    while j < len(R):
        start = max(free, t(R[j][0]))
        while j + 1 < len(R) and t(R[j + 1][0]) <= start: j += 1
        free = start + R[j][1]; done.append((j, free)); j += 1
    return done


def session(system, video, out, max_fps=30):
    sid = os.path.basename(video)[:-4]
    return save(system.name, sid, *read_all(system, video, max_fps), out)


def save(name, sid, R, N, fps, out):
    """The four results of one session from its reads."""
    nxt = [r[0] for r in R[1:]] + [N]
    exact = [(r[0], e) for r, e in zip(R, nxt)]; done = live(R, N, fps); ms = sorted(r[1] for r in R) or [0]
    at = lambda T: min(N, int(np.ceil(T * fps / 1000 - 1e-9)))                       # first frame shown at or after time T
    show = [((at(e), at(done[n + 1][1]) if n + 1 < len(done) else N), R[j]) for n, (j, e) in enumerate(done)]
    near = [((max(0, R[j][0] - AHEAD * fps // 1000, at(e - DELAY)), min(N, (R[done[n + 1][0]][0] if n + 1 < len(done) else N) + HOLD * fps // 1000)), R[j]) for n, (j, e) in enumerate(done)]
    wait = [exact[j] for j, _ in done]; shown = sorted({f for a, b in wait for f in range(a, b)})
    res = {name: {'masks': masks(R, N, exact)},
           f'{name}-live-show': {'masks': [[a, b, *box] for (a, b), (_, _, B) in show if b > a for box in B]},
           f'{name}-live-buffer': {'masks': join((a, b, *box) for (a, b), (_, _, B) in near if b > a for box in B)},
           f'{name}-live-wait': {'masks': masks([R[j] for j, _ in done], N, wait), 'shown': shown}}
    for n, j in res.items():
        os.makedirs(f'{out}/{n}', exist_ok=True)
        path = f'{out}/{n}/{sid}.json'
        with open(path + '~', 'w') as f:
            json.dump(j, f)
        os.replace(path + '~', path)
    delay = sorted(e - 1000 * R[j][0] / fps for j, e in done) or [0]
    timing = {'frames': N, 'fps': fps, 'reads': [[r[0], round(r[1], 2)] for r in R], 'ms_p50': ms[len(ms) // 2], 'ms_p95': ms[int(.95 * (len(ms) - 1))],
               'live_reads': len(done), 'wait_delay_ms_p50': delay[len(delay) // 2], 'buffer_delay_ms': DELAY, 'wait_shown': len(shown) / max(1, N)}
    with open(f'{out}/{name}/{sid}.time.json', 'w') as f:
        json.dump(timing, f)
    return f'{sid}: {len(R)} reads, {ms[len(ms) // 2]:.0f} ms median, {ms[int(.95 * (len(ms) - 1))]:.0f} ms p95, live reads {len(done)}, waiting stream shows {100 * len(shown) / max(1, N):.0f}% of frames'


if __name__ == '__main__':
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); P.add_argument('system'); P.add_argument('split'); P.add_argument('out')
    P.add_argument('--fps', type=int, default=30); P.add_argument('--part', default='0/1'); P.add_argument('--sessions', nargs='*'); A, rest = P.parse_known_args()
    S = load(A.system, rest); pi, pn = map(int, A.part.split('/')); V = sorted(glob.glob(A.split + '/*.mp4'))[pi::pn]
    if A.sessions: V = [v for v in V if os.path.basename(v)[:-4] in A.sessions]
    try:
        for v in V:
            if os.path.exists(f'{A.out}/{S.name}/{os.path.basename(v)[:-4]}.time.json'): continue
            print(session(S, v, A.out, A.fps), flush=True)
    finally: getattr(S, 'close', lambda: None)()
