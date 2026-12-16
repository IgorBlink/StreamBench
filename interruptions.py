"""Measure time with at least one ordinary word half covered in a saved Clean run."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from clean.metrics import coverage, score
from clean.scenes import FPS


def trace(record):
    frames = hidden = lost_words = episodes = longest = streak = 0
    for step in record["steps"]:
        for count, boxes in step["runs"]:
            frames += count
            words = coverage(record["width"], record["height"], step["words"], boxes)["covered_50"]
            if not words:
                streak = 0
                continue
            episodes += int(streak == 0)
            streak += count
            longest = max(longest, streak)
            hidden += count
            lost_words += count * words
    return dict(frames=frames, affected_frames=hidden, lost_word_frames=lost_words,
                episodes=episodes, longest_frames=longest)


def aggregate(rows):
    frames = sum(r["frames"] for r in rows)
    affected = sum(r["affected_frames"] for r in rows)
    return dict(frames=frames, affected_frames=affected, affected_pct=100 * affected / frames,
                affected_seconds=affected / FPS, episodes=sum(r["episodes"] for r in rows),
                affected_sessions=sum(r["affected_frames"] > 0 for r in rows),
                sessions=len(rows), longest_frames=max(r["longest_frames"] for r in rows))


def evaluate(folder):
    # Re-score all sessions first, including dwell, dimensions and coverage validation.
    base = score(folder)
    rows, layouts = [], {}
    for key, reference in base["by_session"].items():
        record = json.loads((folder / f"{key}.json").read_text())
        row = trace(record)
        if (row["frames"], row["lost_word_frames"]) != (reference["frames"], reference["covered_50"]):
            raise ValueError(f"Coverage changed in {key}")
        rows.append(row)
        layouts.setdefault(record["kind"], []).append(row)
    return dict(version=base["version"], inputs_sha256=base["inputs_sha256"],
                scorer_sha256=base["scorer_sha256"], analysis_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                fps=FPS, total=aggregate(rows), by_layout={k: aggregate(v) for k, v in layouts.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(evaluate(parser.parse_args().folder), indent=2))
