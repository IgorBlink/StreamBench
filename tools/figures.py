"""Build the self-contained README graphics from local aggregate results."""
import argparse
import csv
from html import escape
import json
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"
ASSETS = DOCS / "assets"
DATA = DOCS / "results"
INK, GREY, HAIR, WHITE = "#17191e", "#5d6571", "#dce0e6", "#ffffff"
RED, DARK_RED, BLACK = "#ff493e", "#cc3127", "#000000"
MONO = "Menlo,Consolas,DejaVu Sans Mono,monospace"
SANS = "Helvetica Neue,Arial,DejaVu Sans,sans-serif"


class Figure:
    def __init__(self, title, height, background=WHITE):
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="{height}" '
            f'viewBox="0 0 1080 {height}" role="img" aria-label="{escape(title)}">',
            f'<title>{escape(title)}</title>',
            f'<rect width="1080" height="{height}" fill="{background}"/>',
        ]

    def label(self, x, y, content, size=18, color=INK, *, bold=False, mono=False, align="start"):
        self.parts.append(
            f'<text x="{x}" y="{y}" font-family="{MONO if mono else SANS}" font-size="{size}" '
            f'font-weight="{700 if bold else 400}" text-anchor="{align}" fill="{color}">'
            f'{escape(str(content))}</text>'
        )

    def line(self, a, b, c, d, color=HAIR, weight=1):
        self.parts.append(f'<path d="M{a} {b}L{c} {d}" stroke="{color}" stroke-width="{weight}"/>')

    def dot(self, x, y, radius, fill):
        self.parts.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{fill}"/>')

    def mark(self, name, transform):
        # Preserve the approved master paths, including the original red dot.
        svg = (ASSETS / f"Blink-{name}.svg").read_text()
        body = svg.split(">", 1)[1].rsplit("</svg>", 1)[0]
        self.parts.append(f'<g transform="{transform}">{body}</g>')

    def render(self):
        return "\n".join([*self.parts, "</svg>", ""])


def hero():
    f = Figure("StreamBench by Blink. The same digits can be a public count or a private code.", 292, BLACK)
    f.mark("li", "translate(33 23) scale(.49)")
    f.mark("wordmark", "translate(101 37) scale(.019)")
    f.label(40, 177, "StreamBench", 78, WHITE, bold=True)
    f.label(44, 240, "A privacy benchmark for livestreams", 23, "#c6c8cd")
    # The right-hand pair depicts the synthetic example bundled with the CLI.
    f.line(630, 44, 630, 247, "#34363a")
    for y, title, color in [(85, "FRAME COUNT", "#bfc3ca"), (187, "SIGN-IN CODE", RED)]:
        f.label(676, y, title, 16, color, mono=True)
        f.label(674, y + 37, "482913", 30, WHITE, mono=True)
        f.line(815, y + 25, 861, y + 25, color, 2)
        f.line(855, y + 19, 861, y + 25, color, 2)
        f.line(855, y + 31, 861, y + 25, color, 2)
    f.label(897, 122, "482913", 30, WHITE, mono=True)
    for i in range(6):
        f.dot(906 + 18 * i, 213, 6, RED)
    f.line(674, 150, 1034, 150, "#34363a")
    return f.render()


def rankings(track):
    with (DATA / f"{track}.csv").open(encoding="utf8") as file:
        rows = list(csv.DictReader(file))
    title = "Classic" if track == "classic" else "Street"
    unit = "screen clips" if track == "classic" else "street clips"
    count, n = rows[0]["sessions"], rows[0]["appearances"]
    tail = 154 + 38 * len(rows)
    f = Figure(f"{title} · archived offline results", tail + 74)
    f.label(32, 48, f"{title}  /  Offline results", 32, bold=True)
    f.label(32, 83, f"{count} hidden {unit}   ·   {n} secret appearances   ·   Higher scores are better", 19, GREY)
    left, right = 302, 776
    f.label(32, 129, "SYSTEM", 15, GREY, mono=True)
    f.label(885, 129, "SCORE", 15, GREY, mono=True, align="end")
    f.label(1044, 129, "LEAKED", 15, GREY, mono=True, align="end")

    def pos(value):
        return round(left + float(value) * (right - left) / 100, 2)

    for x in range(0, 101, 20):
        f.label(pos(x), 129, x, 15, GREY, mono=True, align="middle")
        f.line(pos(x), 145, pos(x), tail - 9, HAIR)
    f.line(32, 145, 1046, 145)
    for i, row in enumerate(rows):
        y = 164 + 38 * i
        home = row["id"].startswith("heka-guard")
        color = DARK_RED if home else INK
        f.label(32, y + 6, row["system"], 18, color, bold=home)
        f.line(left, y, right, y, "#ebedf1")
        lo, hi = pos(row["low"]), pos(row["high"])
        f.line(lo, y, hi, y, RED if home else "#8895a8", 3)
        for edge in (lo, hi):
            f.line(edge, y - 5, edge, y + 5, color)
        f.dot(pos(row["score"]), y, 6, RED if home else INK)
        f.label(885, y + 6, f"{float(row['score']):.1f}", 18, color, mono=True, bold=True, align="end")
        f.label(1044, y + 6, f"{row['leaked']} / {n}", 17, GREY, mono=True, align="end")
    f.line(32, tail - 9, 1046, tail - 9)
    f.label(32, tail + 22, "Dots show scores. Lines show 95% bootstrap intervals across clips.", 17, GREY)
    f.label(32, tail + 49, "Red marks Guard variants. The last column counts exposed appearances before weighting by type.", 16, GREY)
    return f.render()


def clean():
    report = json.loads((DATA / "clean.json").read_text())
    f = Figure("Clean · ordinary text hidden by two Guard builds", 388)
    f.label(32, 48, "Clean  /  Unnecessary masking", 32, bold=True)
    f.label(32, 83, "100 synthetic sessions   ·   No secrets   ·   Lower rates are better", 19, GREY)
    f.line(540, 120, 540, 345)
    groups = [
        (32, "Word-frames half hidden", "half_hidden", "word_frames", 10),
        (572, "Frames losing at least one word", "interrupted", "frames", 100),
    ]
    for x, name, num, den, limit in groups:
        f.label(x, 149, name, 22, bold=True)
        for j, model in enumerate(report["models"]):
            y = 196 + 70 * j
            rate = model[num] * 100 / model[den]
            f.label(x, y, model["build"], 18, GREY)
            f.label(x + 465, y, f"{rate:.3f}%" if limit == 10 else f"{rate:.2f}%",
                    19, DARK_RED if j else INK, bold=True, mono=True, align="end")
            f.line(x, y + 22, x + 465, y + 22, "#ebedf1", 13)
            f.line(x, y + 22, round(x + 465 * rate / limit, 2), y + 22, RED if j else "#414855", 13)
        f.label(x, 333, f"{report['paired'][den]:,} {den.replace('_','-')}  /  axis 0–{limit}%", 15, GREY, mono=True)
    return f.render()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    charts = {"hero": hero(), "classic": rankings("classic"), "street": rankings("street"), "clean": clean()}
    for name, svg in charts.items():
        path = ASSETS / (name + ".svg")
        if args.check:
            if svg != path.read_text(encoding="utf8"):
                raise SystemExit(f"Regenerate {path.name}")
        else:
            path.write_text(svg, encoding="utf8")


if __name__ == "__main__":
    main()
