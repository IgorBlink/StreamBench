from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from streambench.cli import main
from streambench.demo import timing_demo


class DemoTests(unittest.TestCase):
    def test_one_frame_matters(self):
        with TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            out = Path(tmp)
            timing_demo(out)
            for case, leaks in (("on-time", 0), ("one-frame-late", 1)):
                result = json.loads((out / f"{case}.json").read_text())
                self.assertEqual(result["appearances"], 1)
                self.assertEqual(result["leaked"], leaks)
                self.assertEqual(result["strict"]["leaked"], leaks)
                self.assertEqual(result["lookalike_visible"], 1)
                self.assertEqual(result["leaked_over_200ms"], 0)

    def test_reject_existing_output_before_loading_adapter(self):
        from contextlib import redirect_stderr

        with TemporaryDirectory() as tmp, redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit) as exit_status:
                main(["run", "--out", tmp, "--adapter", "unavailable.py"])
            self.assertEqual(exit_status.exception.code, 2)
            self.assertEqual(list(Path(tmp).iterdir()), [])
