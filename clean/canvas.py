"""Render invented UI with a word box for every visible whitespace-delimited token."""
from functools import lru_cache
from pathlib import Path
import os
import re

from PIL import Image, ImageDraw, ImageFont

# Font profiles produce different images. Do not pool or rank runs across profiles.
APPLE = Path("/System/Library/Fonts")
DEJAVU = Path(os.getenv("STREAMBENCH_FONTS", "/usr/share/fonts/truetype/dejavu"))
USE_APPLE = "STREAMBENCH_FONTS" not in os.environ and (APPLE / "Menlo.ttc").is_file()


def font_path(mono, bold):
    if USE_APPLE:
        return APPLE / ("Menlo.ttc" if mono else "HelveticaNeue.ttc")
    family = "DejaVuSansMono" if mono else "DejaVuSans"
    return DEJAVU / (family + ("-Bold" if bold else "") + ".ttf")



@lru_cache(maxsize=64)
def font(mono, bold, px):
    return ImageFont.truetype(str(font_path(mono, bold)), px, index=int(bold and USE_APPLE))


@lru_cache(maxsize=8192)
def line_layout(s, mono, bold, px, limit):
    f = font(mono, bold, px)
    if f.getlength(s) > limit:
        lo, hi = 0, len(s)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if f.getlength(s[:mid] + "…") <= limit:
                lo = mid
            else:
                hi = mid - 1
        s = s[:lo].rstrip() + "…"
    # Use a shared baseline for every word. Positions include leading spaces.
    _, top, _, _ = f.getbbox(s, anchor="ls")
    words = []
    for match in re.finditer(r"\S+", s):
        left = round(f.getlength(s[:match.start()]))
        x, y, right, bottom = f.getbbox(match.group(), anchor="ls")
        if right > x and bottom > y:
            words.append((left + x, y - top, left + right, bottom - top))
    return s, top, words


class Canvas:
    def __init__(self, variant):
        self.ru = bool(variant % 2)
        self.dark = variant in (0, 1, 4, 7, 8)
        self.small = variant in (2, 4, 5, 8, 9)
        self.scale = 2 if variant >= 6 else 1
        self.w, self.h = (1728, 1117) if self.scale == 2 else (1920, 1080)
        dark = ('#17191d', '#21242a', '#f2f3f7', '#adb4c1', '#89baff', '#383d46', '#29364b')
        light = ('#ffffff', '#f4f6f9', '#1d2531', '#5c6879', '#175cba', '#dce1e7', '#e4edff')
        self.bg, self.panel, self.fg, self.muted, self.accent, self.line, self.soft = dark if self.dark else light
        self.image = Image.new("RGB", (self.w * self.scale, self.h * self.scale), self.bg)
        self.draw = ImageDraw.Draw(self.image)
        self.words = []

    def rect(self, x, y, w, h, color, r=0):
        if w <= 0 or h <= 0:
            return
        k = self.scale
        b = (round(x*k), round(y*k), round((x+w)*k)-1, round((y+h)*k)-1)
        if b[2] < b[0] or b[3] < b[1]:
            return
        if r:
            self.draw.rounded_rectangle(b, radius=round(k*r), fill=color)
        else:
            self.draw.rectangle(b, fill=color)

    def text(self, x, y, string, size=16, color=None, *, mono=False, bold=False, width=None):
        k = self.scale
        x, y, px = round(x*k), round(y*k), round(size*k)
        w, h = self.image.size
        limit = min(w-x, round(width*k)) if width is not None else w-x
        if limit < px or y >= h or not str(string).strip():
            return
        s, top, words = line_layout(str(string), mono, bold, px, limit)
        self.draw.text((x, y-top), s, font=font(mono, bold, px), fill=color or self.fg, anchor="ls")
        for a, b, u, v in words:
            box = (max(0, x+a), max(0, y+b), min(w, x+u), min(h, y+v))
            if box[0] < box[2] and box[1] < box[3]:
                self.words.append(box)
