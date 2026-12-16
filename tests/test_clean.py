import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from clean import VERSION
from clean.compare import compare
from clean.metrics import aggregate, coverage, score, score_session
from clean.run import predict
from clean.scenes import DWELL, FPS, SESSIONS, render


def sample():
    return dict(width=20, height=10, steps=[
        dict(words=[[0, 0, 10, 10], [10, 0, 20, 10]], runs=[[dwell, []]]) for dwell in DWELL
    ])


class MetricsTests(unittest.TestCase):
    def test_repeated_and_overlapping_masks(self):
        boxes = [[0, 0, 3, 10], [0, 0, 3, 10], [2, 0, 3, 10]]
        result = coverage(10, 10, [(0, 0, 10, 10)], boxes)
        self.assertEqual(result["masked_pixels"], 50)
        self.assertEqual(result["covered_50"], 1)
        self.assertEqual(result["touched"], 1)

    def test_clip_offscreen_and_exact_thresholds(self):
        word = [(0, 0, 10, 10)]
        for area in [0, 1, 9, 10, 49, 50, 99, 100]:
            boxes = [[-8, -8, 3, 3], [10, 0, 1, 1], [0, 10, 20, 2]]
            boxes += [[i % 10, i // 10, 1, 1] for i in range(area)]
            counts = coverage(10, 10, word, boxes)
            self.assertEqual(counts["masked_pixels"], area)
            self.assertEqual(counts["masked_frames"], int(area > 0))
            self.assertEqual(counts["covered_10"], int(area >= 10))
            self.assertEqual(counts["covered_50"], int(area >= 50))

    def test_partial_background(self):
        counts = coverage(20, 10, [(5, 0, 10, 8)], [[-2, -2, 4, 4], [18, 8, 4, 4]])
        self.assertEqual(counts["masked_pixels"], 8)
        self.assertEqual(counts["masked_frames"], 1)
        self.assertEqual(counts["text_frames"], 0)

    def test_unequal_dwell_and_streak_across_steps(self):
        record = sample()
        mask = [[-2, 0, 10, 12]]
        record["steps"][0]["runs"] = [[24, []], [6, mask]]
        record["steps"][1]["runs"] = [[10, mask]]
        record["steps"][2]["runs"] = [[1, []], [4, mask]]
        single = score_session(record)
        result = aggregate([single, score_session(sample())])
        json.dumps(result, allow_nan=False)
        self.assertEqual(result["longest_mask_frames"], 16)
        self.assertEqual(result["word_frames"], 720)
        self.assertEqual(result["covered_50"], 20)
        self.assertEqual(result["masked_seconds"], 20/FPS)
        self.assertEqual(result["sessions_text"], 1)

    def test_fail_closed_on_bad_traces(self):
        for change in ({"words": []}, {"words": [[0, 0, 0, 1]]}, {"runs": [[1, []]]},
                       {"runs": [[30, None]]}, {"runs": [[30, [[0, 0, -1, 8]]]]}):
            record = sample()
            record["steps"][0].update(change)
            with self.assertRaises(ValueError):
                score_session(record)

    def test_missing_or_partial_manifest(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            with self.assertRaises(FileNotFoundError):
                score(path)
            meta = dict(sessions=SESSIONS[:-1], dwell=DWELL, fps=FPS, version=VERSION)
            (path / "manifest.json").write_text(json.dumps(meta))
            with self.assertRaises(ValueError):
                score(path)

    def test_stateful_detector_sees_every_frame(self):
        class Detector:
            count = 0

            def read(self, _):
                self.count += 1
                return [(self.count, 0, 3, 4)]

        result = list(predict(Detector(), None, 30))
        self.assertEqual(len(set(result)), 30)

    def test_batch_must_return_every_prediction(self):
        class BadDetector:
            def read_repeated(self, _, count):
                return [[]] * (count-1)

        with self.assertRaises(ValueError):
            list(predict(BadDetector(), None, 30))

    def test_comparison_requires_the_same_inputs(self):
        with self.assertRaises(ValueError):
            compare({"inputs_sha256": "a"}, {"inputs_sha256": "b"})

    def test_generated_sessions(self):
        self.assertEqual(len(set(SESSIONS)), 100)
        self.assertEqual(sum(DWELL), 6*FPS)
        for kind, v in SESSIONS:
            canvas = render(kind, v, 5)
            w, h = canvas.image.size
            self.assertTrue(canvas.words)
            self.assertTrue(all(0 <= a < x <= w and 0 <= b < y <= h for a, b, x, y in canvas.words))
            self.assertFalse((np.asarray(canvas.image).max(axis=2) == 0).any())


if __name__ == "__main__":
    unittest.main()
