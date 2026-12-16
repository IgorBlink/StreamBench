"""Small offline OCR baseline. Install Tesseract with the English language data."""
import csv
import hashlib
import io
import os
from pathlib import Path
import re
import shutil
import subprocess

import cv2


# A deliberately simple policy. Numbers in ordinary text can trigger this.
PATTERN = re.compile(r"\b\d{4,8}\b|\S+@\S+\.\S+|\b(?:\d{1,3}\.){3}\d{1,3}\b")
INTERVAL = 30


class System:
    name = "tesseract-rules"

    def __init__(self, argv):
        self.exe = shutil.which("tesseract")
        if not self.exe:
            raise ValueError("Install Tesseract with the English language data first.")
        version = subprocess.check_output([self.exe, "--version"], text=True).splitlines()[0]
        languages = subprocess.check_output([self.exe, "--list-langs"], text=True)
        directory = re.search(r'"(.+)"', languages.splitlines()[0])
        if not directory or "eng" not in languages.splitlines():
            raise ValueError("Tesseract could not locate the English language data.")
        trained = Path(directory.group(1)) / "eng.traineddata"
        self.metadata = dict(engine=version, eng_sha256=hashlib.sha256(trained.read_bytes()).hexdigest(),
                             interval_reads=INTERVAL, psm=11, language="eng")

    def reset(self, width, height, fps):
        self.index = 0
        self.boxes = []

    def read(self, frame):
        if self.index % INTERVAL == 0:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            ok, image = cv2.imencode(".pgm", gray)
            if not ok:
                raise ValueError("Could not encode input for OCR")
            result = subprocess.run(
                [self.exe, "stdin", "stdout", "-l", "eng", "--psm", "11", "tsv"],
                input=image.tobytes(), capture_output=True, check=True, timeout=60,
                env={**os.environ, "OMP_THREAD_LIMIT": "1"},
            )
            rows = csv.DictReader(io.StringIO(result.stdout.decode()), delimiter="\t", quoting=csv.QUOTE_NONE)
            self.boxes = [(int(r["left"]) - 3, int(r["top"]) - 3, int(r["width"]) + 6, int(r["height"]) + 6)
                          for r in rows if r["level"] == "5" and PATTERN.search(r["text"] or "")]
        self.index += 1
        return self.boxes
