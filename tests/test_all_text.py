import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from classic.all_text import compare, run


EMPTY = {"masks": []}


def scene():
    items = [dict(id=i, type=kind) for i, kind in enumerate(("text", "lookalike", "ignore", "secret"))]
    return dict(id="clip", frames=4, items=items,
                tracks=[[i, 1, 3, i * 20, 0, 10, 10, 0, 1, 0] for i in range(4)])


class AllTextTests(unittest.TestCase):
    def test_count_short_tracks_union_and_frame_swaps(self):
        old = {"masks": [[1, 2, 0, 0, 3, 10], [1, 2, 2, 0, 3, 10], [2, 3, 0, 0, 4, 10]]}
        new = {"masks": [[1, 3, 20, 0, 50, 10]]}
        counts = compare(scene(), old, new)
        both = counts["all"]
        self.assertEqual(both["tracks"], 2)
        self.assertEqual(both["track_frames_observations"], 4)
        self.assertEqual(both["track_frames_restored"], 1)
        self.assertEqual(both["track_frames_new"], 2)
        self.assertEqual(both["frames_observations"], 2)
        self.assertEqual(both["frames_new"], 1)
        self.assertEqual(both["frames_restored"], 0)
        self.assertEqual(counts["text"]["track_frames_after"], 0)
        self.assertEqual(counts["lookalike"]["track_frames_before"], 0)

    def test_no_sampling_and_no_double_count_of_frame(self):
        data = scene()
        data["tracks"] = [data["tracks"][1]] * 121
        totals = compare(data, EMPTY, {"masks": [[1, 2, 20, 0, 5, 10]]})["all"]
        self.assertEqual(totals["track_frames_after"], 121)
        self.assertEqual(totals["frames_after"], 1)

    def test_reject_incomplete_or_invalid_timelines(self):
        for bad in (dict(EMPTY, shown=[0, 1]), {"masks": [[0, 5, 0, 0, 1, 1]]},
                    {"masks": [[0, 1, 0, 0, -1, 1]]}):
            with self.assertRaises(ValueError):
                compare(scene(), bad, EMPTY)

    def test_missing_category_is_unmeasured(self):
        data = scene()
        data["tracks"] = data["tracks"][:1]
        with TemporaryDirectory() as tmp:
            split = Path(tmp)
            results = split / "masks"
            results.mkdir()
            (results / "clip.json").write_text(json.dumps(EMPTY))
            labels = split / "clip.json"
            labels.write_text(json.dumps(data))
            result = run(split, results, results)
            self.assertIsNone(result["counts"]["lookalike"])
            self.assertEqual(len(result["sha256"]["clip"]), 3)
            with self.assertRaises(ValueError):
                run(split, results, results, ["clip", "clip"])
            labels.write_text(json.dumps(dict(data, tracks=[])))
            with self.assertRaises(ValueError):
                run(split, results, results)
