"""Cover high-contrast text-like regions without trying to classify their content."""
import cv2
import numpy as np


class System:
    name = "text-regions"
    metadata = {"version": 1, "max_side": 960, "gradient_threshold": 48}

    def __init__(self, argv):
        self.kernel = np.ones((3, 13), dtype=np.uint8)

    def reset(self, width, height, fps):
        self.scale = min(1.0, self.metadata["max_side"] / max(width, height))

    def read(self, frame):
        small = cv2.resize(frame, None, fx=self.scale, fy=self.scale, interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        edges = cv2.convertScaleAbs(cv2.Sobel(gray, cv2.CV_16S, 1, 0))
        _, mask = cv2.threshold(edges, self.metadata["gradient_threshold"], 255, cv2.THRESH_BINARY)
        joined = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, self.kernel)
        contours, _ = cv2.findContours(joined, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        boxes = []
        for contour in contours:
            x, y, width, height = cv2.boundingRect(contour)
            if 5 <= height <= 60 and width >= max(15, height):
                boxes.append([round(v / self.scale) for v in (x - 3, y - 3, width + 6, height + 6)])
        return sorted(boxes)

    def read_repeated(self, frame, count):
        return [self.read(frame)] * count
