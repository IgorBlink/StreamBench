import unittest

from interruptions import aggregate, trace


def run(*steps):
    words = [[0, 0, 10, 10], [10, 0, 20, 10]]
    return trace(dict(width=20, height=10, steps=[dict(words=words, runs=runs) for runs in steps]))


class InterruptionTests(unittest.TestCase):
    def test_overlaps_and_exact_half(self):
        row = run([(4, [[0, 0, 4, 10], [0, 0, 4, 10]]), (3, [[0, 0, 5, 10]])])
        self.assertEqual(row["affected_frames"], 3)
        self.assertEqual(row["lost_word_frames"], 3)
        self.assertEqual(row["episodes"], 1)

    def test_two_words_count_as_one_interruption(self):
        row = run([(5, [[0, 0, 20, 10]])], [(2, [[10, 0, 10, 10]]), (3, []), (1, [[0, 0, 5, 10]])])
        self.assertEqual(row["lost_word_frames"], 13)
        self.assertEqual(row["affected_frames"], 8)
        self.assertEqual(row["episodes"], 2)
        self.assertEqual(row["longest_frames"], 7)

    def test_streaks_reset_between_sessions(self):
        a = run([(2, [[0, 0, 20, 10]])])
        b = run([(3, [[0, 0, 20, 10]])])
        c = run([(5, [])])
        summary = aggregate([a, b, c])
        self.assertEqual(summary["episodes"], 2)
        self.assertEqual(summary["affected_pct"], 50)
        self.assertEqual(summary["affected_sessions"], 2)
        self.assertEqual(summary["longest_frames"], 3)
        self.assertEqual(aggregate([c])["longest_frames"], 0)
