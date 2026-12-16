---
pretty_name: StreamBench 1.1
viewer: false
tags:
- video
- evaluation
- privacy
- livestreaming
- synthetic
size_categories:
- n<1K
---
# StreamBench 1.1

[GitHub](https://github.com/IgorBlink/StreamBench) · [Browse files](https://huggingface.co/datasets/Igorblinkk/StreamBench/tree/main) · [Checksums](https://huggingface.co/datasets/Igorblinkk/StreamBench/blob/main/public.tsv) · [Blink](https://huggingface.co/Igorblinkk/Blink-4.3M)

StreamBench measures how well livestream filters hide secrets, keep ordinary text readable, and preserve smooth playback.

![Examples from games, desktop applications, street scenes and secret-free screens](https://huggingface.co/datasets/Igorblinkk/StreamBench/resolve/main/sessions.jpg)

## Dataset

This release includes 560 development sessions. The full benchmark contains 790 sessions. We reserve 230 clips for separate evaluation.

| Track | Development | Held out | Files |
|---|---:|---:|---|
| [Classic](https://huggingface.co/datasets/Igorblinkk/StreamBench/tree/main/public) | 400 | 200 | Games, apps, popups and notifications |
| [Street](https://huggingface.co/datasets/Igorblinkk/StreamBench/tree/main/irl-public) | 60 | 30 | Moving street views with location clues |
| [Clean](https://huggingface.co/datasets/Igorblinkk/StreamBench/blob/main/clean/sessions.json) | 100 | 0 | Locally rendered screens with no secrets |
| **Total** | **560** | **230** | **790 sessions** |

Each Classic and Street session pairs an MP4 with JSON labels. The StreamBench Python package renders Clean from the session schedule. Use the development split for evaluation and keep it out of training data.

[Watch Classic](https://huggingface.co/datasets/Igorblinkk/StreamBench/resolve/main/public/public-0372.mp4) · [Classic labels](https://huggingface.co/datasets/Igorblinkk/StreamBench/blob/main/public/public-0372.json) · [Watch Street](https://huggingface.co/datasets/Igorblinkk/StreamBench/resolve/main/irl-public/irl-public-0011.mp4) · [Street labels](https://huggingface.co/datasets/Igorblinkk/StreamBench/blob/main/irl-public/irl-public-0011.json)

## Download

Start with two videos and their labels (8.27 MB). No account or token is required.

```sh
python -m pip install "huggingface_hub>=1,<2"
hf download Igorblinkk/StreamBench --repo-type dataset --local-dir ./streambench-data \
  --include 'public/public-0372.*' --include 'irl-public/irl-public-0011.*'
```

Download the full development set (12.17 GB).

```sh
hf download Igorblinkk/StreamBench --repo-type dataset --local-dir ./streambench-data
```

## Run a model

With the [StreamBench package](https://github.com/IgorBlink/StreamBench#quickstart) installed, test a bundled filter. Replace it with your [Python adapter](https://github.com/IgorBlink/StreamBench/blob/main/docs/public.md#bring-your-own-model) for the full evaluation.

```sh
export STREAMBENCH_DATA="$PWD/streambench-data"
streambench evaluate --quick --baseline text-regions --out runs/quick
streambench evaluate --model my_filter.py --out runs/full
```

## Labels and scoring

Each JSON file contains `items` with synthetic values and categories, and `tracks` with their positions over time. Each track stores the item ID, first frame, exclusive end frame, x, y, width, height, first character, exclusive end character and context index. Coordinates use source pixels. The checksum file lists the path, byte count and SHA-256 of each video and label file.

The video score combines protection, visibility and smoothness. StreamBench reports partial exposures separately. Clean measures unnecessary masking. See the [scoring rules](https://github.com/IgorBlink/StreamBench/blob/main/docs/scoring.md).

Classic uses synthetic screens. Street combines [Poly Haven panoramas](https://polyhaven.com/hdris) with synthetic location clues. Credentials and other sensitive values are fictional. Do not try to use them.
