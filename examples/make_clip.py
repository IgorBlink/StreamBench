"""Write a three-second synthetic input clip for a local Classic integration check."""
import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

from clean.canvas import font
from streambench.demo import fixture, save


def render(data, frame):
    image = Image.new("RGB", (data["width"], data["height"]), "#111317")
    draw = ImageDraw.Draw(image)
    for key, start, end, x, y, w, h, *_ in data["tracks"]:
        if start <= frame < end:
            item = data["items"][key]
            label = item["type"] == "text"
            color = "#bac3d1" if label else "#ffffff"
            face = font(True, False, 25)
            cell = w / len(item["value"])
            for i, char in enumerate(item["value"]):
                center = x + (i + 0.5) * cell, y + h / 2
                draw.text(center, char, font=face, fill=color, anchor="mm")
    return cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR)


def make(out):
    data = fixture()
    out.mkdir(exist_ok=False, parents=True)
    video = out / (data["id"] + ".mp4")
    writer = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"mp4v"), data["fps"],
                             (data["width"], data["height"]))
    if not writer.isOpened():
        raise RuntimeError("OpenCV needs an MP4V encoder to create the example")
    try:
        for start in (0, 30, 60):
            image = render(data, start)
            for _ in range(30):
                writer.write(image)
    finally:
        writer.release()
    save(video.with_suffix(".json"), data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    make(parser.parse_args().out)
