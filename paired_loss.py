"""Compare half-covered words at the same positions and frames of two Clean runs."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import repeat
import json
from pathlib import Path

import numpy as np

from clean.metrics import score


def hidden(words, boxes):
    """Return word indices. The caller has validated all boxes with the Clean scorer."""
    if not boxes:
        return set()
    lost = set()
    for i, (left, top, right, bottom) in enumerate(words):
        mask = None
        for x, y, w, h in boxes:
            if x >= right or y >= bottom or x+w <= left or y+h <= top:
                continue
            if mask is None:
                mask = np.zeros((bottom-top, right-left), dtype=bool)
            mask[max(0, y-top):y+h-top, max(0, x-left):x+w-left] = True
        if mask is not None and 2 * np.count_nonzero(mask) >= mask.size:
            lost.add(i)
    return lost


def frames(step):
    for duration, boxes in step["runs"]:
        yield from repeat(hidden(step["words"], boxes), duration)


def changes(before, after):
    counts = Counter(word_frames=0, restored=0, newly_hidden=0, still_hidden=0,
                     frames=0, cleared_frames=0, new_interrupted_frames=0, still_interrupted_frames=0)
    for a, b in zip(before["steps"], after["steps"], strict=True):
        if a["sha256"] != b["sha256"] or a["words"] != b["words"]:
            raise ValueError("The images and word labels must match")
        for old, new in zip(frames(a), frames(b), strict=True):
            counts["word_frames"] += len(a["words"])
            counts["restored"] += len(old - new)
            counts["newly_hidden"] += len(new - old)
            counts["still_hidden"] += len(old & new)
            counts["frames"] += 1
            counts["cleared_frames"] += bool(old) and not new
            counts["new_interrupted_frames"] += not old and bool(new)
            counts["still_interrupted_frames"] += bool(old) and bool(new)
    return counts


def compare(before, after):
    a, b = score(before), score(after)
    if a["inputs_sha256"] != b["inputs_sha256"] or a["by_session"].keys() != b["by_session"].keys():
        raise ValueError("Different inputs or sessions")
    total, layouts = Counter(), {}
    for key, base in a["by_session"].items():
        left, right = (json.loads((folder / f"{key}.json").read_text()) for folder in (before, after))
        row = changes(left, right)
        for field, result in (("restored", base), ("newly_hidden", b["by_session"][key])):
            if (row["word_frames"] != result["word_frames"] or row["frames"] != result["frames"]
                    or row[field] + row["still_hidden"] != result["covered_50"]):
                raise ValueError(f"Coverage differs from the Clean scorer in {key}")
        total.update(row)
        layouts.setdefault(left["kind"], Counter()).update(row)
    return dict(version=a["version"], inputs_sha256=a["inputs_sha256"], scorer_sha256=a["scorer_sha256"],
                analysis_sha256=sha256(Path(__file__).read_bytes()).hexdigest(), total=total, by_layout=layouts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.before, args.after), indent=2))
