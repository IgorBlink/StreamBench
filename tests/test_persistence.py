import unittest
from persistence import trace

A = [0, 0, 5, 10]
B = [10, 0, 5, 10]


def step(*runs):
    return dict(words=[[0, 0, 10, 10], [10, 0, 20, 10]], runs=runs)


class PersistenceTests(unittest.TestCase):
    def test_changing_loss_is_not_persistent(self):
        row = trace(dict(steps=[step((3, [A]), (1, [B]))]))
        self.assertEqual(row["interrupted_frames"], 4)
        self.assertEqual(row["persistent_interrupted_frames"], 0)
        self.assertEqual(row["persistent_lost_word_frames"], 0)

    def test_fixed_loss_survives_changes_to_other_boxes(self):
        row = trace(dict(steps=[step((2, [A, B]), (7, [B, B]))]))
        self.assertEqual(row["word_frames"], 18)
        self.assertEqual(row["lost_word_frames"], 11)
        self.assertEqual(row["persistent_lost_word_frames"], 9)
        self.assertEqual(row["persistent_interrupted_frames"], 9)
        self.assertEqual(row["first_frame_lost_words"], 2)
        self.assertEqual(row["last_frame_lost_words"], 1)

    def test_reset_between_images(self):
        row = trace(dict(steps=[step((2, [A])), step((3, [B])), step((5, []))]))
        self.assertEqual(row["frames"], 10)
        self.assertEqual(row["steps"], 3)
        self.assertEqual(row["persistent_steps"], 2)
        self.assertEqual(row["persistent_lost_word_frames"], 5)

    def test_one_clear_frame_breaks_persistence(self):
        row = trace(dict(steps=[step((3, [B]), (1, []), (8, [B]))]))
        self.assertEqual(row["lost_word_frames"], 11)
        self.assertEqual(row["persistent_steps"], 0)
