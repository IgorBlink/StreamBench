"""Keep the recorded OCR reference tied to the adapter and public input set."""
from hashlib import sha256
import json
from pathlib import Path
from unittest import TestCase

from clean.run import file_hash
from streambench.dataset import CATALOG, inputs
from streambench.verify import RECORDS


class ReferenceTests(TestCase):
    def test_baseline_matches_sources_and_quick_ids(self):
        record = json.loads((RECORDS / "tesseract.json").read_text())
        manifest = record["manifest"]
        root = Path(__file__).resolve().parents[1]
        self.assertTrue(manifest["quick"])
        self.assertEqual(manifest["adapter"]["sha256"], file_hash(root / "streambench/baselines/tesseract_rules.py"))
        self.assertEqual(manifest["public_catalog_sha256"], sha256(CATALOG.read_bytes()).hexdigest())
        for key, stems in inputs(quick=True)[0].items():
            self.assertEqual([record[key]["id"]], [Path(stem).name for stem in stems])
            self.assertLessEqual(record[key]["leaked"], record[key]["appearances"])
        self.assertEqual(record["clean"]["frames"], 1800)
