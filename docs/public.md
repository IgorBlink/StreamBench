# Run the 560 development sessions

Download the videos and labels from [Hugging Face](https://huggingface.co/datasets/Igorblinkk/StreamBench) without an account. The Python package renders Clean locally. We reserve 230 other clips for held-out evaluation.

| Selection | Classic | Street | Clean | Video and label download |
|---|---:|---:|---:|---:|
| `--quick` | 1 | 1 | 10 | 8.27 MB |
| `--track classic` | 400 | 0 | 0 | 11.05 GB |
| `--track street` | 0 | 60 | 0 | 1.12 GB |
| `--track clean` | 0 | 0 | 100 | None |
| Default | 400 | 60 | 100 | 12.17 GB |

The quick run uses `public-0372` and `irl-public-0011` with ten Clean layouts. Never compare quick scores with the [archived hidden results](results.md).

## Install once

Use Python 3.11 or newer and [the required fonts](setup.md#install). Choose either a wheel from the [release](https://github.com/IgorBlink/StreamBench/releases/tag/v0.1.0) or the pinned Git installation. Both install the same CLI. No public package index account is needed.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "streambench-privacy[full] @ git+https://github.com/IgorBlink/StreamBench.git@v0.1.0"
streambench --version
streambench download --plan
```

For a downloaded wheel, use `python -m pip install "./streambench_privacy-0.1.0-py3-none-any.whl[full]"` from its folder in place of the Git install. The base package supports Clean and the local timing demo. The full extra adds OpenCV and the Hugging Face client.

### With a local copy

Choose the parent containing both `public/` and `irl-public/`. The command reads the original files in place.

```sh
export STREAMBENCH_DATA="/path/to/streambench-1.1-pack"
streambench download --offline
streambench evaluate --offline --quick --reference --out runs/control
```

### Download from Hugging Face

Run a reference evaluation with the two sample clips and ten Clean sessions. You can also [browse all files](https://huggingface.co/datasets/Igorblinkk/StreamBench/tree/main) or download the [Clean schedule](https://huggingface.co/datasets/Igorblinkk/StreamBench/resolve/main/clean/sessions.json).

```sh
streambench evaluate --quick --reference --out runs/control
```

The runner fetches only missing files. It checks every selected video and label against [the versioned catalog](../streambench/public.tsv) before loading the adapter. Repeating a verified download requires no Hub requests. Use `--revision` to select a specific Hub commit. A matching mirror can be selected through `--repo` or `STREAMBENCH_REPO`. The checksums remain pinned. Set `--data-dir` or `STREAMBENCH_DATA` to change the default folder `~/.cache/streambench/1.1`.

To prefetch all 460 videos and their labels, run `streambench download`. Keep enough disk space for the 12.17 GB payload, temporary files and evaluation outputs. If a transfer stops, rerun the download. If a checksum fails, move the named file aside before retrying. Clean sessions render at evaluation time and need no dataset download.

## Bring your own model

Start with an intentionally bad detector to verify that filtering changes the report.

```sh
streambench evaluate --quick --baseline top-band --out runs/band
streambench compare runs/control runs/band
```

Copy the [example adapter](../streambench/baselines/top_band.py) to `my_filter.py`. Your adapter can wrap PyTorch, ONNX, Core ML or another runtime. Load the model once in `System.__init__`, clear tracking in `reset`, and return integer rectangles in original pixels from `read`. See the [adapter interface](setup.md#connect-your-model). The argument to `--model` is a trusted Python file. A weight file alone does not define image preprocessing or how to interpret the output.

```python
class System:
    def __init__(self, argv):
        self.model = load_my_model()  # replace with your loader

    def reset(self, width, height, fps):
        pass  # clear any tracking state here

    def read(self, frame):
        # Convert BGR to RGB only if your model expects RGB.
        return self.model.rectangles(frame)  # [(x, y, width, height), ...]
```

After the quick check, remove `--quick` to run all 560 sessions.

```sh
streambench evaluate --quick --model my_filter.py --out runs/smoke
streambench evaluate --model my_filter.py --out runs/full
```

A tool that exports rendered MP4s or JSON predictions can use the [standalone video scorer](../classic/README.md). That path supports Classic and Street. Clean needs frame-level rectangles.

## Read the reports

- `summary.json` records per-track results, software versions, scorer and catalog fingerprints, and adapter metadata. Save the model weight hash and settings in `System.metadata` for reproducibility.
- `classic/summary.json` and `street/summary.json` contain offline scores, exposure counts for both the half and any-character rules, uncertainty intervals and breakdowns. The video runner reads changed frames up to 30 times a second. The per-read timings exclude decoding and exclude end-to-end playback.
- `clean/summary.json` measures word loss and `clean/interruptions.json` measures how often any word is obscured. Both use the same saved predictions. Compare runs only when the Clean input fingerprints match.
- Additional video prediction folders simulate immediate display, waiting and buffering. Use the [timing rules](scoring.md#live-timing) and the standalone scorer to analyze them.

Use a fresh output directory per evaluation. Check that every expected session finished before quoting results. Keep scores separate across tracks. A no-mask filter can pass Clean while exposing every secret.

## Maintainer verification

Run `python -m tools.hub_upload "$STREAMBENCH_DATA"` for a local dry run. It checks all 920 files and adds the dataset card, the pinned catalog and the Clean schedule. It never enumerates unrelated folders. Uploading requires an explicit private destination. See the [dataset card](huggingface.md) and [distribution status](../NOTICE.md).
