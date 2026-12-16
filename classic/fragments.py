"""Count any readable secret characters in paired Classic mask timelines."""
import argparse
import json
from pathlib import Path

import numpy as np

from classic import score
from classic.all_text import masks


def count(sessions):
    """Count scored appearances whose longest exposed run spans at least one character."""
    return sum(row[10] > 0 for session in sessions for row in session["rows"])


def compare(before, after):
    """Pair the original scorer's eligible appearances, including short open runs."""
    lengths = []
    for a, b in zip(before, after, strict=True):
        if "error" in a or "error" in b or a["id"] != b["id"]:
            raise ValueError("Missing or unpaired results")
        for x, y in zip(a["rows"], b["rows"], strict=True):
            # Same kind, first frame and length in the frozen annotation order.
            if (x[0], x[9], x[11]) != (y[0], y[9], y[11]):
                raise ValueError("Unpaired appearances")
            lengths.append((x[10], y[10]))
    return summarize(lengths)


def summarize(lengths):
    if not lengths:
        raise ValueError("No eligible secret appearances")
    return dict(appearances=len(lengths), before=sum(x > 0 for x, y in lengths),
                after=sum(y > 0 for x, y in lengths), new=sum(not x and y > 0 for x, y in lengths),
                longer=sum(y > x for x, y in lengths), max_run=max(y for x, y in lengths))


def run(split, before, after, sessions=None):
    if sessions is None:
        sessions = sorted(p.stem for p in split.glob("*.json"))
    if not sessions or len(set(sessions)) != len(sessions):
        raise ValueError("Missing or duplicate sessions")
    lengths = []
    for sid in sessions:
        if Path(sid).name != sid:
            raise ValueError("Expected a session ID")
        path = split / (sid + ".json")
        labels = json.loads(path.read_text())
        if labels["id"] != sid:
            raise ValueError("Session ID mismatch")
        readers = [masks(labels, json.loads((folder / path.name).read_text())) for folder in (before, after)]
        items = {row["id"]: row for row in labels["items"]}
        for key, tracks in score.appearances(labels):
            item = items[key]
            n = len(item["value"])
            seen = np.zeros(n, dtype=bool)
            for row in tracks:
                seen[row[7]:row[8]] = True
            if n and seen.mean() >= score.HALF:
                lengths.append(tuple(score.longest(r.secret(tracks, n, item["kind"] == "qr")[0]) for r in readers))
    return summarize(lengths)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("split", "before", "after"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--sessions", nargs="+")
    print(json.dumps(run(**vars(parser.parse_args())), indent=2))
