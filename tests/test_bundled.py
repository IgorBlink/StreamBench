from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from streambench.baselines import ADAPTERS
from streambench.compare import compare
from streambench.verify import RECORDS, verify


class BundledTests(unittest.TestCase):
    def test_components_are_pinned(self):
        for name, path in ADAPTERS.items():
            record = json.loads((RECORDS / f"{name}.json").read_text())
            self.assertEqual(record["manifest"]["adapter"]["sha256"], sha256(path.read_bytes()).hexdigest())
            self.assertEqual(record["classic"]["appearances"], 30)
            self.assertEqual(record["street"]["appearances"], 38)
            self.assertEqual(record["clean"]["frames"], 1800)

    def test_street_baseline_has_an_additional_partial_exposure(self):
        report = json.loads((RECORDS / "text-regions.json").read_text())["street"]
        self.assertEqual((report["leaked"], report["any_fragment"], report["appearances"]), (35, 36, 38))

    def test_different_inputs_or_tracks_cannot_be_compared(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        manifest = json.loads((RECORDS / "reference.json").read_text())["manifest"]
        common = dict(sessions=10, inputs_sha256="a", covered_50_pct=0, interrupted_pct=0)
        for name in ("a", "b"):
            (root / name).mkdir()
            (root / name / "summary.json").write_text(json.dumps(dict(**manifest, tracks={"clean": common})))
        with redirect_stdout(StringIO()) as lines:
            compare(root / "a", root / "b")
        self.assertIn("0.000 pp", lines.getvalue())
        common["inputs_sha256"] = "b"
        for tracks in ({"clean": common}, {"classic": common}):
            (root / "b/summary.json").write_text(json.dumps(dict(**manifest, tracks=tracks)))
            with self.assertRaisesRegex(ValueError, "Different"):
                compare(root / "a", root / "b")

    def test_old_report_explains_how_to_add_fragment_counts(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        (root / "manifest.json").write_text('{"quick": true}')
        (root / "clean").mkdir()
        (root / "clean/manifest.json").write_text('{"fonts": {}}')
        (root / "classic").mkdir()
        (root / "classic/summary.json").write_text('{"session_ids": ["clip"]}')
        with self.assertRaisesRegex(ValueError, "Repeat the quick run"):
            verify(root)

    def test_full_run_does_not_pass_quick_verification(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        (root / "manifest.json").write_text('{"quick": false}')
        with self.assertRaisesRegex(ValueError, "quick"):
            verify(root)
