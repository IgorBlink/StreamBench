"""Score clean inputs. A word-frame is one visible token box for one displayed frame."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from . import VERSION
from .scenes import DWELL, FPS, SESSIONS


def coverage(width, height, words, boxes):
    """Union clipped masks before counting pixels or testing token coverage."""
    if not boxes:
        return Counter()
    covered = np.zeros((height, width), dtype=bool)
    for x, y, w, h in boxes:
        if any(type(n) is not int for n in (x, y, w, h)) or min(w, h) <= 0:
            raise ValueError("Invalid mask")
        covered[max(y, 0):max(y+h, 0), max(x, 0):max(x+w, 0)] = True
    pixels = int(np.count_nonzero(covered))
    counts = Counter(masked_pixels=pixels, masked_frames=int(pixels > 0))
    for x, y, right, bottom in words:
        n = np.count_nonzero(covered[y:bottom, x:right])
        if n:
            area = (right-x) * (bottom-y)
            counts["touched"] += 1
            counts["covered_10"] += int(10*n >= area)
            counts["covered_50"] += int(2*n >= area)
    counts["text_frames"] = int(counts["touched"] > 0)
    return counts


def score_session(record):
    width, height = record["width"], record["height"]
    if len(record["steps"]) != len(DWELL):
        raise ValueError("Incomplete session")
    totals = Counter(sessions=1, masked_pixels=0, masked_frames=0, text_frames=0,
                     touched=0, covered_10=0, covered_50=0)
    streak = 0
    for step, dwell in zip(record["steps"], DWELL):
        words = step.get("words")
        if not words:
            raise ValueError("Missing ordinary text labels")
        for x, y, right, bottom in words:
            if (any(type(n) is not int for n in (x, y, right, bottom))
                    or not (0 <= x < right <= width and 0 <= y < bottom <= height)):
                raise ValueError("Invalid word box")
        frames = 0
        for count, boxes in step["runs"]:
            if type(count) is not int or count <= 0:
                raise ValueError("Invalid frame count")
            frames += count
            if not isinstance(boxes, list):
                raise ValueError("Missing prediction list")
            stats = coverage(width, height, words, boxes)
            totals.update({k: v*count for k, v in stats.items()})
            streak = streak + count if stats["masked_frames"] else 0
            totals["longest_mask_frames"] = max(totals["longest_mask_frames"], streak)
        if frames != dwell:
            raise ValueError("Missing or extra predictions")
        totals.update(frames=dwell, word_frames=dwell*len(words), pixels=dwell*width*height)
    totals["sessions_masked"] = int(totals["masked_frames"] > 0)
    totals["sessions_text"] = int(totals["text_frames"] > 0)
    return totals


def aggregate(rows):
    counts = Counter()
    for row in rows:
        counts.update(row)
    counts["longest_mask_frames"] = max(r["longest_mask_frames"] for r in rows)
    return dict(counts, masked_seconds=counts["masked_frames"]/FPS,
                text_seconds=counts["text_frames"]/FPS,
                masked_time_pct=100*counts["masked_frames"]/counts["frames"],
                text_time_pct=100*counts["text_frames"]/counts["frames"],
                screen_pct=100*counts["masked_pixels"]/counts["pixels"],
                touched_pct=100*counts["touched"]/counts["word_frames"],
                covered_10_pct=100*counts["covered_10"]/counts["word_frames"],
                covered_50_pct=100*counts["covered_50"]/counts["word_frames"])


def score(folder):
    manifest = json.loads((folder / "manifest.json").read_text())
    sessions = [tuple(s) for s in manifest["sessions"]]
    if (manifest["version"] != VERSION or manifest["fps"] != FPS
            or tuple(manifest["dwell"]) != DWELL or sessions not in (SESSIONS, SESSIONS[::10])):
        raise ValueError("Unsupported version, timing or session list")
    rows, groups = {}, {}
    inputs = sha256()
    for kind, v in sessions:
        key = f"{kind}-{v}"
        record = json.loads((folder / f"{key}.json").read_text())
        if (record["kind"], record["variant"]) != (kind, v):
            raise ValueError(f"Wrong session in {key}")
        size = (1920, 1080) if v < 6 else (3456, 2234)
        if (record["width"], record["height"]) != size:
            raise ValueError(f"Wrong dimensions in {key}")
        rows[key] = score_session(record)
        groups.setdefault(kind, []).append(rows[key])
        for step in record["steps"]:
            if len(bytes.fromhex(step["sha256"])) != 32:
                raise ValueError("Invalid input fingerprint")
            inputs.update(bytes.fromhex(step["sha256"]))
            inputs.update(json.dumps(step["words"], separators=(",", ":")).encode())
    return dict(version=VERSION, inputs_sha256=inputs.hexdigest(),
                scorer_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                total=aggregate(rows.values()), by_layout={k: aggregate(v) for k, v in groups.items()},
                by_session={k: aggregate([v]) for k, v in rows.items()})


def report(folder):
    results = score(Path(folder))
    path = Path(folder) / "summary.json"
    path.write_text(json.dumps(results, indent=2) + "\n")
    print("Layout       sessions hit   mask time   text time   words ≥10%   words ≥50%")
    for name, row in [*results["by_layout"].items(), ("ALL", results["total"])]:
        print(f"{name:12} {row['sessions_masked']:4}/{row['sessions']:<4} "
              f"   {row['masked_time_pct']:7.2f}%    {row['text_time_pct']:7.2f}%"
              f"    {row['covered_10_pct']:7.2f}%      {row['covered_50_pct']:7.2f}%")
    print(path)
