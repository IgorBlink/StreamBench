import random
import unittest

from clean.metrics import coverage
from paired_loss import changes, hidden

WORDS = [[0, 0, 10, 10], [8, 0, 18, 10], [6, 8, 9, 13]]
LEFT, RIGHT = [[0, 0, 5, 10]], [[13, 0, 5, 10]]


def record(*runs):
    return dict(steps=[dict(sha256="same", words=WORDS, runs=runs)])


class PairedLossTests(unittest.TestCase):
    def test_equal_totals_can_hide_a_regression(self):
        row = changes(record((3, LEFT)), record((3, RIGHT)))
        self.assertEqual((row["restored"], row["newly_hidden"], row["still_hidden"]), (3, 3, 0))
        self.assertEqual(row["still_interrupted_frames"], 3)
        self.assertEqual(row["cleared_frames"], 0)

    def test_different_run_boundaries(self):
        row = changes(record((2, []), (4, LEFT)), record((4, LEFT), (2, [])))
        self.assertEqual((row["new_interrupted_frames"], row["cleared_frames"]), (2, 2))
        self.assertEqual(row["still_hidden"], 2)
        self.assertEqual(row["word_frames"], 18)

    def test_reject_misaligned_traces(self):
        a = record((2, LEFT))
        with self.assertRaises(ValueError):
            changes(a, record((1, LEFT)))
        for key in ("words", "sha256"):
            b = record((2, LEFT))
            b["steps"][0][key] = None
            with self.assertRaises(ValueError):
                changes(a, b)

    def test_union_and_clipping_match_clean(self):
        rng = random.Random(402)
        for _ in range(200):
            boxes = [[rng.randint(-8, 19), rng.randint(-9, 14), rng.randint(1, 15), rng.randint(1, 15)]
                     for _ in range(rng.randint(0, 8))]
            found = hidden(WORDS, boxes + boxes)
            expected = {i for i, word in enumerate(WORDS) if coverage(18, 13, [word], boxes)["covered_50"]}
            self.assertEqual(found, expected)
