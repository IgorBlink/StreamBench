"""Compare every labelled ordinary track on two complete Classic mask timelines."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from classic import score


def masks(data, trace):
    n = data["frames"]
    if "shown" in trace and trace["shown"] != list(range(n)):
        raise ValueError("Expected every frame in order")
    for row in trace["masks"]:
        if (len(row) != 6 or not all(type(v) is int for v in row)
                or not 0 <= row[0] < row[1] <= n or min(row[4:]) <= 0):
            raise ValueError("Invalid mask")
    return score.Masks(data, trace)


def hidden(reader, track):
    # Match Classic's half-area rule on the whole labelled rectangle.
    result = np.zeros(track[2] - track[1], dtype=bool)
    for a, b, share in reader.spans([*track[:7], 0, 1, 0]):
        result[a - track[1]:b - track[1]] = share[0] >= .5
    return result


def changes(old, new, prefix):
    return {prefix + "_observations": len(old), prefix + "_before": int(old.sum()),
            prefix + "_after": int(new.sum()), prefix + "_new": int((~old & new).sum()),
            prefix + "_restored": int((old & ~new).sum())}


def compare(data, before, after):
    readers = masks(data, before), masks(data, after)
    kinds = {item["id"]: item["type"] for item in data["items"]}
    if len(kinds) != len(data["items"]):
        raise ValueError("Repeated item ID")
    n = data["frames"]
    totals = {}
    for kind in ("text", "lookalike", "all"):
        totals[kind] = Counter()
    affected = np.zeros((2, n), dtype=bool)
    annotated = np.zeros(n, dtype=bool)
    for row in data["tracks"]:
        kind = kinds[row[0]]
        if kind in ("secret", "ignore"):
            continue
        start, end = row[1:3]
        if kind not in ("text", "lookalike") or not 0 <= start < end <= n or min(row[5:7]) <= 0:
            raise ValueError("Invalid ordinary track")
        old, new = (hidden(r, row) for r in readers)
        counts = changes(old, new, "track_frames")
        for key in (kind, "all"):
            totals[key].update(counts)
            totals[key]["tracks"] += 1
        affected[0, start:end] |= old
        affected[1, start:end] |= new
        annotated[start:end] = True
    totals["all"].update(changes(*affected[:, annotated], "frames"))
    return totals


def run(split, before, after, sessions=None):
    if sessions is None:
        sessions = sorted(p.stem for p in split.glob("*.json"))
    if not sessions or len(set(sessions)) != len(sessions):
        raise ValueError("Missing or duplicate sessions")
    totals = {k: Counter() for k in ("text", "lookalike", "all")}
    hashes = {}
    for sid in sessions:
        if Path(sid).name != sid:
            raise ValueError("Expected a session ID")
        files = [(d / (sid + ".json")).read_bytes() for d in (split, before, after)]
        data, a, b = map(json.loads, files)
        if data["id"] != sid:
            raise ValueError("Session ID mismatch")
        hashes[sid] = [sha256(raw).hexdigest() for raw in files]
        for name, values in compare(data, a, b).items():
            totals[name].update(values)
    if not totals["all"]["tracks"]:
        raise ValueError("No ordinary tracks")
    return dict(sha256=hashes, counts={k: v or None for k, v in totals.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("split", "before", "after"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--sessions", nargs="+")
    print(json.dumps(run(**vars(parser.parse_args())), indent=2))
