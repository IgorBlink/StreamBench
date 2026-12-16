import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from classic.fragments import compare, count, run


class Fragments(unittest.TestCase):
    def test_new_and_longer_even_when_half_rule_passes(self):
        def clip(lengths):
            return [dict(id="sample", rows=[["kind"] + [0]*9 + [n, 20] for n in lengths])]
        self.assertEqual(count(clip([0, 1]) + clip([0, 2])), 2)
        result = compare(clip([0, 1, 1]), clip([1, 2, 0]))
        self.assertEqual(result, dict(appearances=3, before=2, after=2, new=1, longer=2, max_run=2))
        for other in (clip([1]), clip([]), [dict(id="different", rows=[])]):
            with self.assertRaises(ValueError):
                compare(clip([1, 2]), other)
        with self.assertRaises(ValueError):
            compare(clip([]), clip([]))

    def test_one_character_only_on_one_frame(self):
        data = dict(id="clip0001", frames=4, fps=30, width=100, height=60, language="en", dark=False,
                    game="fixture", shots=[[0, "desktop", ""]], via=["form"],
                    items=[dict(id=0, type="secret", value="abcdef", kind="code", group="test")],
                    tracks=[[0, 0, 4, 0, 0, 60, 10, 0, 6, 0]])
        with TemporaryDirectory() as tmp:
            split = Path(tmp)
            first, second = split / "first", split / "second"
            first.mkdir()
            second.mkdir()
            name = "clip0001.json"
            (split / name).write_text(json.dumps(data))
            (first / name).write_text(json.dumps(dict(masks=[[0, 4, 0, 0, 60, 10]])))
            (second / name).write_text(json.dumps(dict(masks=[[0, 3, 0, 0, 60, 10], [3, 4, 0, 0, 50, 10]])))
            counts = run(split, first, second)
            self.assertEqual(counts, dict(appearances=1, before=0, after=1, new=1, longer=1, max_run=1))
