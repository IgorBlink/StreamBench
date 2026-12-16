"""Sanity checks on aggregate scores. Private predictions are not needed."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import unittest
from xml.etree import ElementTree

from tools import figures


class ArchivedScores(unittest.TestCase):
    def test_comparisons(self):
        for name, clips, appearances, systems in [("classic", 21, 518, 19), ("street", 30, 753, 13)]:
            with (figures.DATA / (name + ".csv")).open(encoding="utf8") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(set(r["id"] for r in rows)), systems)
            self.assertEqual(len(rows), systems)
            last = 100
            for row in rows:
                with self.subTest(track=name, system=row["system"]):
                    self.assertEqual((int(row["sessions"]), int(row["appearances"])), (clips, appearances))
                    self.assertTrue(0 <= int(row["long_leaks"]) <= int(row["leaked"]) <= appearances)
                    visibility = [float(row[k]) for k in row if k.endswith("_visible") and row[k]]
                    self.assertEqual(len(visibility), 3 if name == "classic" else 2)
                    score = float(row["score"])
                    self.assertTrue(0 <= score <= last)
                    last = score
                    self.assertTrue(0 <= float(row["low"]) <= float(row["high"]) <= 100)
                    self.assertEqual(len(bytes.fromhex(row["report_sha256"])), 32)
                    privacy = 1 - float(row["leak_by_kind"])
                    self.assertAlmostEqual(score, 100 * privacy * sum(visibility) / len(visibility)
                                           * float(row["smoothness"]))

    def test_score_table_matches_export(self):
        with (figures.DATA / "streambench-1.1.csv").open() as src:
            rows = list(csv.DictReader(src))
        self.assertEqual(len({row["system"] for row in rows}), 8)
        page = (figures.DOCS / "results.md").read_text()
        for row in rows:
            self.assertIn(f"| {row['system']} | {float(row['score']):.1f} |", page)
            self.assertTrue(row["source"])
        self.assertEqual((rows[0]["system"], rows[0]["score"]), ("Blink", "99.6"))
        for row in rows[1:]:
            self.assertEqual((row["clips"], row["appearances"], row["mode"]), ("51", "1271", "Offline"))

    def test_missing_sample_counts_are_not_inferred(self):
        with (figures.DATA / "streambench-1.1.csv").open() as src:
            blink = next(csv.DictReader(src))
        self.assertEqual(blink["source"], "Blink team")
        self.assertFalse(any(blink[key] for key in ("clips", "appearances", "mode", "split")))

    def test_clean_pair(self):
        clean = json.loads((figures.DATA / "clean.json").read_text())
        scorer = Path(__file__).resolve().parents[1] / "clean/metrics.py"
        self.assertEqual(clean["scorer_sha256"], sha256(scorer.read_bytes()).hexdigest())
        before, after = clean["models"]
        shared = clean["paired"]
        for key in ("word_frames", "frames"):
            self.assertEqual(before[key], shared[key])
            self.assertEqual(after[key], shared[key])
        self.assertEqual(before["half_hidden"], shared["restored"] + shared["still_hidden"])
        self.assertEqual(after["half_hidden"], shared["newly_hidden"] + shared["still_hidden"])
        self.assertEqual(before["interrupted"], shared["cleared_frames"] + shared["still_interrupted_frames"])
        self.assertEqual(after["interrupted"], shared["new_interrupted_frames"] + shared["still_interrupted_frames"])

    def test_charts(self):
        charts = {"classic": figures.rankings("classic"), "street": figures.rankings("street"),
                  "clean": figures.clean(), "hero": figures.hero()}
        for name, svg in charts.items():
            self.assertEqual((figures.ASSETS / f"{name}.svg").read_text(encoding="utf8"), svg)
            ElementTree.fromstring(svg)
