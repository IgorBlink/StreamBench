import unittest

from classic.score import labelled_report, percentage


class ClassicTests(unittest.TestCase):
    def test_no_secret_appearances(self):
        with self.assertRaises(ValueError):
            labelled_report([dict(rows=[])])

    def test_missing_ordinary_labels_are_unmeasured(self):
        event = ["example", "group", "popup", False, 0, 1, 17, False, False, 0, 0, 4]
        row = dict(rows=[event], text={"lookalike|version": (1, 2)}, minutes=1,
                   game="race", language="en", fps=30, height=720, dark=False,
                   game_visible=1, smooth=1)
        result = labelled_report([row])
        self.assertIsNone(result["text_visible"])
        self.assertEqual(percentage(result["text_visible"]), "unmeasured")
        self.assertEqual(result["lookalike_visible"], 0.5)
        self.assertEqual(result["score"], 75)
