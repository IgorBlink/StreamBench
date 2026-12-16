"""Compare saved Clean predictions on the same inputs, scored by the same code."""
from argparse import ArgumentParser
from pathlib import Path

from .metrics import score


def compare(base, candidate):
    if base["inputs_sha256"] != candidate["inputs_sha256"]:
        raise ValueError("Different images or word labels. Check the fonts, renderer and session list.")
    keys = ("masked_time_pct", "text_time_pct", "covered_10_pct", "covered_50_pct")
    print("Change in percentage points. Negative means less covered.")
    print("Layout         mask time   text time    words ≥10%   words ≥50%")
    for name in [*base["by_layout"], "ALL"]:
        a, b = (s["total"] if name == "ALL" else s["by_layout"][name] for s in (base, candidate))
        print(f"{name:12}" + "".join(f"{b[k]-a[k]:+12.2f}" for k in keys))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    compare(score(args.base), score(args.candidate))
