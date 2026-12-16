"""How often does the same word stay hidden for an entire unchanged Clean screen?"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from clean.metrics import score
import paired_loss


def trace(record):
    totals = Counter()
    for step in record["steps"]:
        # Never match a word by position across different source images.
        states = list(paired_loss.frames(step))
        persistent = set.intersection(*states)
        frames = len(states)
        totals.update(
            steps=1, frames=frames, word_frames=frames * len(step["words"]),
            interrupted_frames=sum(bool(s) for s in states),
            persistent_interrupted_frames=frames if persistent else 0,
            persistent_steps=int(bool(persistent)),
            lost_word_frames=sum(map(len, states)),
            persistent_lost_word_frames=frames * len(persistent),
            first_frame_lost_words=len(states[0]),
            last_frame_lost_words=len(states[-1]),
        )
    return totals


def evaluate(folder):
    baseline = score(folder)
    total, layouts = Counter(), {}
    for key, ref in baseline["by_session"].items():
        record = json.loads((folder / f"{key}.json").read_text())
        row = trace(record)
        for name, field in (("lost_word_frames", "covered_50"), ("frames", "frames"), ("word_frames", "word_frames")):
            if row[name] != ref[field]:
                raise ValueError(f"Clean count mismatch for {key} in {name}")
        total.update(row)
        layouts.setdefault(record["kind"], Counter()).update(row)
    return dict(version=baseline["version"], inputs_sha256=baseline["inputs_sha256"],
                scorer_sha256=baseline["scorer_sha256"], analysis_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                coverage_sha256=sha256(Path(paired_loss.__file__).read_bytes()).hexdigest(), total=total, by_layout=layouts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(evaluate(parser.parse_args().folder), indent=2))
