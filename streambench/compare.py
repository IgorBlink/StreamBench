"""Compare two complete summaries only when their scoring inputs match."""
import json


def compare(before, after):
    a, b = [json.loads((p / "summary.json").read_text()) for p in (before, after)]
    for key in ("quick", "public_catalog_sha256", "classic_scorer_sha256", "clean_scorer_sha256"):
        if a[key] != b[key]:
            raise ValueError(f"Different {key}. Run both adapters with the same benchmark and selection.")
    a, b = a["tracks"], b["tracks"]
    if a.keys() != b.keys():
        raise ValueError("Different tracks")
    lines = []
    for track in a:
        left, right = a[track], b[track]
        if left["sessions"] != right["sessions"]:
            raise ValueError(f"Different number of {track} sessions")
        if track == "clean":
            if left["inputs_sha256"] != right["inputs_sha256"]:
                raise ValueError("Different Clean inputs. Check renderer and fonts.")
            for label, key in (("word loss", "covered_50_pct"), ("interruptions", "interrupted_pct")):
                delta = right[key] - left[key]
                lines.append(f"Clean {label}   {left[key]:.3f}% → {right[key]:.3f}%  ({delta:+.3f} pp)")
        else:
            ids = [json.loads((p / track / "summary.json").read_text())["session_ids"]
                   for p in (before, after)]
            if ids[0] != ids[1] or left["appearances"] != right["appearances"]:
                raise ValueError(f"Different {track} clips or exposure denominators")
            fragment = "unavailable"
            if "any_fragment" in left and "any_fragment" in right:
                fragment = f"{left['any_fragment']} → {right['any_fragment']}"
            lines.append(f"{track.title()} ({left['appearances']} appearances)   "
                         f"half exposed {left['leaked']} → {right['leaked']}, any fragment {fragment}, "
                         f"score {left['score']:.2f} → {right['score']:.2f}")
    print("\n".join(lines))
