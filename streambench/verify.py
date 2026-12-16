"""Check a quick baseline against its recorded offline results."""
from hashlib import sha256
import json
from pathlib import Path

from .baselines import ADAPTERS

RECORDS = Path(__file__).parent / "baselines"


def snapshot(root):
    def read(path):
        return json.loads((root / path).read_text())

    manifest = read("manifest.json")
    if not manifest["quick"]:
        raise ValueError("This check requires --quick")
    checks = dict(manifest=manifest, fonts=read("clean/manifest.json")["fonts"])
    for track in ("classic", "street"):
        report = read(f"{track}/summary.json")
        if "any_fragment" not in report:
            raise ValueError("This report lacks fragment counts. Repeat the quick run with the latest version.")
        sid, = report["session_ids"]
        masks = (root / track / "offline" / f"{sid}.json").read_bytes()
        checks[track] = dict(id=sid, mask_sha256=sha256(masks).hexdigest(),
                             leaked=report["leaked"], appearances=report["appearances"],
                             score=report["score"], any_fragment=report["any_fragment"])
    report = read("clean/summary.json")
    counts = read("clean/interruptions.json")["total"]
    checks["clean"] = dict(inputs_sha256=report["inputs_sha256"],
                           word_frames=report["total"]["word_frames"],
                           words_lost=report["total"]["covered_50"],
                           frames=counts["frames"], interrupted=counts["affected_frames"])
    return checks


def verify(root):
    actual = snapshot(root)
    adapter = actual["manifest"]["adapter"]["name"]
    names = {path.stem: name for name, path in ADAPTERS.items()}
    names["no-masks"] = "reference"
    if adapter not in names:
        raise ValueError("Use an all-track --quick run with --reference or --baseline")
    key = names[adapter]
    expected = json.loads((RECORDS / f"{key}.json").read_text())
    differences = [k for k in expected if actual[k] != expected[k]]
    if differences:
        raise ValueError(f"{key} differs in " + ", ".join(differences)
                         + ". Compare versions, fonts, input and adapter hashes before comparing scores.")
    print(f"{key} matched the recorded setup, video masks, scores and Clean counts. Timing excluded.")
