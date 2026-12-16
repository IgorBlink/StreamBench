"""Record detector predictions once. Re-score without running the model again."""
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path

import numpy as np
from PIL import __version__ as pillow_version

from . import VERSION
from .canvas import font_path
from .scenes import DWELL, FPS, render


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def provenance():
    fonts = {font_path(m, b) for m in (False, True) for b in (False, True)}
    if any(not p.is_file() for p in fonts):
        raise FileNotFoundError("Set STREAMBENCH_FONTS to a directory containing the four DejaVu fonts")
    return dict(version=VERSION, fps=FPS, dwell=DWELL, pillow=pillow_version,
                fonts={p.name: file_hash(p) for p in sorted(fonts)},
                code={p.name: file_hash(p) for p in sorted(Path(__file__).parent.glob("*.py"))})


def predict(system, bgr, count):
    if hasattr(system, "read_repeated"):
        results = system.read_repeated(bgr, count)
    else:
        results = [system.read(bgr) for _ in range(count)]
    if len(results) != count:
        raise ValueError("The detector must return one prediction per input frame")
    for boxes in results:
        rects = []
        for box in boxes:
            if len(box) != 4 or any(not isinstance(x, (int, np.integer)) for x in box):
                raise ValueError("Expected integer x, y, width, height")
            x, y, w, h = map(int, box)
            if w <= 0 or h <= 0:
                raise ValueError("Empty or inverted mask")
            rects.append((x, y, w, h))
        yield tuple(sorted(rects))


def session(system, kind, variant):
    steps = []
    for i, count in enumerate(DWELL):
        c = render(kind, variant, i)
        w, h = c.image.size
        if not i:
            system.reset(w, h, FPS)
        bgr = np.asarray(c.image)[:, :, ::-1].copy()
        frame_hash = sha256(bgr).hexdigest()
        runs = [(sum(1 for _ in group), boxes) for boxes, group in groupby(predict(system, bgr, count))]
        steps.append(dict(sha256=frame_hash, words=c.words, runs=runs))
    return dict(kind=kind, variant=variant, width=w, height=h, language="ru" if c.ru else "en",
                dark=c.dark, small=c.small, steps=steps)


def collect(system, sessions, out, adapter):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    meta = dict(provenance(), adapter=adapter, sessions=sessions,
                detector=getattr(system, "metadata", {}))
    for idx, (kind, v) in enumerate(sessions, start=1):
        record = session(system, kind, v)
        (out / f"{kind}-{v}.json").write_text(json.dumps(record, separators=(",", ":")))
        print(f"{idx}/{len(sessions)}  {kind}-{v}", flush=True)
    # Write the manifest last. Partial output is never a successful run.
    (out / "manifest.json").write_text(json.dumps(meta, indent=2))
