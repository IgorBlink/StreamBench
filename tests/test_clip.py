"""Decode the optional synthetic video and verify the one-second exposure window."""
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


@unittest.skipUnless(find_spec("cv2"), "the optional video extra is not installed")
class ClipTests(unittest.TestCase):
    def test_decoded_clip_matches_the_label(self):
        import cv2
        from examples.make_clip import make

        folder = self.enterContext(TemporaryDirectory())
        split = Path(folder) / "clip"
        make(split)
        video = cv2.VideoCapture(str(split / "demo-0001.mp4"))
        self.addCleanup(video.release)
        visible = []
        for i in range(90):
            ok, image = video.read()
            self.assertTrue(ok)
            self.assertEqual(image.shape, (720, 1280, 3))
            self.assertGreater(image[160:190, 400:520].max(), 180)
            if image[240:270, 400:520].max() > 180:
                visible.append(i)
        self.assertFalse(video.read()[0])
        self.assertEqual(visible, list(range(30, 60)))
