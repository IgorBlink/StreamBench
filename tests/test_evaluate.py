"""The same adapter can score ordinary screens and labelled video."""
from contextlib import redirect_stdout
from importlib.util import find_spec
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from streambench.cli import main


class EvaluationTests(unittest.TestCase):
    def test_skip_fetch_and_model_in_plan(self):
        with patch("streambench.dataset.fetch") as download, redirect_stdout(StringIO()) as output:
            main(["evaluate", "--reference", "--quick", "--plan"])
            self.assertIn("2 videos with labels", output.getvalue())
            self.assertIn("10 locally generated", output.getvalue())
            download.assert_not_called()

    @unittest.skipUnless(find_spec("cv2"), "install the optional video extra")
    def test_score_one_file_per_track(self):
        from examples.make_clip import make
        root = Path(self.enterContext(TemporaryDirectory()))
        make(root / "input")
        clip = root / "input/demo-0001"
        model = Path(__file__).resolve().parents[1] / "examples/top_band.py"
        with patch("streambench.dataset.prepare", return_value=({"classic": [clip], "street": [clip]}, [])):
            with redirect_stdout(StringIO()):
                main(["evaluate", "--quick", "--model", str(model), "--out", str(root / "result")])
        report = json.loads((root / "result/summary.json").read_text())
        self.assertTrue(report["quick"])
        self.assertEqual(report["detector"]["purpose"], "test only")
        for name in ("classic", "street"):
            track = report["tracks"][name]
            self.assertEqual((track["leaked"], track["appearances"]), (1, 1))
            self.assertEqual(track["any_fragment"], 1)
            self.assertGreaterEqual(track["read_ms_p95"], 0)
            self.assertTrue((root / f"result/{name}/offline/demo-0001.json").is_file())
