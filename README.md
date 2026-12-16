# StreamBench 1.1

<a href="https://huggingface.co/datasets/Igorblinkk/StreamBench"><img src="docs/assets/huggingface.svg" alt="" align="absmiddle" width="20"> Hugging Face Dataset</a> · [Python package](https://github.com/IgorBlink/StreamBench/releases/tag/v0.1.0) · [Results](#results-so-far) · [Scoring](docs/scoring.md) · [Blink](https://huggingface.co/Igorblinkk/Blink-4.3M)

StreamBench rewards filters that hide secrets while keeping ordinary text readable and video smooth.

[![Introducing StreamBench. A privacy benchmark for livestreams with 790 simulated sessions.](docs/assets/streambench.gif)](#dataset)

## Quickstart

Use Python 3.11 or newer. The demo runs locally without a GPU or dataset download. [Windows and Linux setup](docs/setup.md)

```sh
python3 -m venv .venv
source .venv/bin/activate
repo=https://github.com/IgorBlink/StreamBench.git
python -m pip install "streambench-privacy[full] @ git+$repo@v0.1.0"
streambench demo
```

## Run a baseline

The quick run downloads two videos and their labels from [Hugging Face](https://huggingface.co/datasets/Igorblinkk/StreamBench) (8.27 MB) and renders ten Clean sessions locally. No sign-in required.

```sh
streambench download --quick
streambench evaluate --quick --baseline text-regions --out runs/regions
```

Compare against a filter that leaves every pixel visible.

```sh
streambench evaluate --quick --reference --out runs/control
streambench compare runs/control runs/regions
```

[Four reproducible baselines](docs/baselines.md) · [Verify an exact match](docs/baselines.md#what-a-match-means) · [Offline setup](docs/public.md#with-a-local-copy)

## Test your model

Wrap your model in a [Python adapter](docs/public.md#bring-your-own-model). It receives BGR frames in order and returns rectangles in pixels. The same adapter works on all three tracks.

```sh
streambench evaluate --quick --model my_filter.py --out runs/quick
streambench download --plan
streambench evaluate --model my_filter.py --out runs/full
```

Read `runs/full/summary.json` for per-track scores. Use `--track classic`, `--track street`, or `--track clean` to run one track.

## Dataset

[![A sample of twenty frames from synthetic gameplay, desktop apps, street views and secret-free screens.](docs/assets/sessions.jpg)](docs/datasets.md)

| Track | Development | Held out | What the filter sees |
|---|---:|---:|---|
| [Classic](docs/datasets.md#classic) | 400 | 200 | Games, apps, popups, and notifications |
| [Street](docs/datasets.md#street) | 60 | 30 | Moving street views with location clues |
| [Clean](docs/clean.md) | 100 | 0 | Ordinary desktop screens with no secrets |
| **Total** | **560** | **230** | **790 sessions** |

The development set contains 460 labelled videos (12.17 GB) and 100 generated Clean sessions. Clean measures unnecessary masking separately from the video score.

[Browse files](https://huggingface.co/datasets/Igorblinkk/StreamBench/tree/main) · [Watch Classic](https://huggingface.co/datasets/Igorblinkk/StreamBench/resolve/main/public/public-0372.mp4) · [Watch Street](https://huggingface.co/datasets/Igorblinkk/StreamBench/resolve/main/irl-public/irl-public-0011.mp4) · [Data and splits](docs/datasets.md) · [File checksums](streambench/public.tsv)

## Results so far

[![StreamBench scores out of 100. Blink 99.6, GLiNER2 35.4, NVIDIA GLiNER-PII 35.2, OpenAI Privacy Filter 31.3, OCR rules 25.9, Microsoft Presidio 16.1, Video Redactor 15.6, OBS YTSucks 12.0.](docs/assets/results.gif)](docs/results.md#streambench-11)

**Blink · 99.6/100**

[Evaluation details](docs/results.md#streambench-11) · [Download CSV](docs/results/streambench-1.1.csv) · [Reproduce a run](CONTRIBUTING.md) · [Distribution](NOTICE.md)
