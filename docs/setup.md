# Setup and first evaluation

The [Python package](https://github.com/IgorBlink/StreamBench/releases/tag/v0.1.0) includes the evaluation commands and baselines. The source checkout also includes tests and an optional video generator. There is no public PyPI release.

See the [560-session guide](public.md) for a single adapter across all three tracks.

## Install

Python 3.11 on Apple silicon is the tested environment. The base install needs NumPy, Pillow and system fonts. The optional video extra adds OpenCV. No model service, API credentials or GPU are required for the examples.

### macOS and Linux

```sh
git clone https://github.com/IgorBlink/StreamBench.git
cd StreamBench
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
streambench demo
```

macOS uses Menlo and Helvetica Neue by default. On Debian or Ubuntu, install the DejaVu fonts with `sudo apt-get install fonts-dejavu-core` if needed. The default Linux directory is `/usr/share/fonts/truetype/dejavu`. To select a specific set of font files, set `STREAMBENCH_FONTS` before running the demo.

### Windows PowerShell

These instructions describe the expected setup. Windows has not been tested for this release. With Python 3.11 and Git installed, place the four fonts below in one directory.

```powershell
git clone https://github.com/IgorBlink/StreamBench.git
Set-Location StreamBench
py -3.11 -m venv .venv
$env:STREAMBENCH_FONTS = "C:\Fonts\DejaVu"
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m streambench demo
```

For a DejaVu profile the renderer reads these exact filenames.

- `DejaVuSans.ttf`
- `DejaVuSans-Bold.ttf`
- `DejaVuSansMono.ttf`
- `DejaVuSansMono-Bold.ttf`

Changing fonts or renderer versions can change word placement. Keep the same input fingerprint when comparing builds.

## Inspect a run

The first demo creates two examples under `runs/demo`.

| Path | Meaning |
|---|---|
| `classic/labels/demo-0001.json` | A sign-in code appears for frames 30 through 59 at 30 fps |
| `classic/on-time/demo-0001.json` | The mask starts on frame 30 |
| `classic/one-frame-late/demo-0001.json` | The mask starts on frame 31 |
| `classic/one-frame-late.json` | One exposure, zero exposures lasting at least 200 ms |
| `clean/manifest.json` | Renderer, fonts, test ordering and adapter identity |
| `clean/summary.json` | Coverage by layout and session |
| `clean/editor-0.json` | An example of a per-session trace |

The one-frame difference is 33.3 ms. Re-score it without running a model.

```sh
python -m classic.score runs/demo/classic/labels runs/demo/classic/one-frame-late --jobs 1
```

## Connect your model

Copy [the runnable example](../streambench/baselines/top_band.py) to a separate file and replace the fixed rectangle with predictions. Adapters execute Python code locally. Only load code you trust.

| Hook | Contract |
|---|---|
| `System(argv)` | Load the model once. Set `name` to a short filesystem-safe identifier for Classic. Clean passes an empty list. |
| `reset(width, height, fps)` | Clear all tracking, queues and masks at a session boundary. |
| `read(frame)` | Accept a NumPy uint8 array of shape H × W × 3 in BGR order. Treat the input as read-only. |
| Return value | A list of integer `(x, y, width, height)` rectangles in original frame coordinates. Return `[]` when clear. |
| Optional `close()` | Release resources after the run. |
| Optional `metadata` | Put JSON-compatible model hashes and settings here for Clean. Omit personal data, local paths and credentials. |

Clean evaluates each displayed frame in order, including duplicates. If your adapter implements `read_repeated(frame, count)`, it must advance the same state and return exactly one prediction list per frame.

### Quick check

```sh
streambench run --adapter examples/top_band.py --quick --out runs/band
python -m clean.compare runs/demo/clean runs/band
python -m paired_loss runs/demo/clean runs/band
python -m interruptions runs/band
python -m persistence runs/band
```

Expect 10 sessions, 1,800 frames and nonzero ordinary-word loss for the band. Absolute percentages depend on fonts. Both reference and candidate must use quick mode for this comparison.

### Full Clean run

Replace `my_filter.py` with your adapter path. The full run uses 100 sessions and 18,000 frames.

```sh
streambench run --reference --out runs/full-reference
streambench run --adapter my_filter.py --out runs/full-filter
python -m clean.compare runs/full-reference runs/full-filter
python -m clean --score runs/full-filter
```

Use a fresh output directory for each run. Re-scoring updates only the saved summary. Read the [Clean guide](clean.md) for metric definitions and limits.

## Run the video example

This optional path creates an artificial 1280 × 720 clip and a matching label file, then sends actual decoded video to the example filter. Use an OpenCV build with an MP4V encoder.

```sh
python -m pip install '.[video]'
python examples/make_clip.py runs/toy
python -m classic.measure examples/top_band.py runs/toy runs/video --fps 30
python -m classic.score runs/toy runs/video/top-band --jobs 1 --out runs/video/score.json
```

Expect **1 of 1 exposed**. The top-band example ignores the code. Run the scorer on two idealized controls generated from the labels to see the effect of timing.

```sh
python -m classic.simple runs/toy runs/control perfect perfect-100ms-late
python -m classic.score runs/toy runs/control/perfect --jobs 1
python -m classic.score runs/toy runs/control/perfect-100ms-late --jobs 1
```

The first control covers the complete code. The second exposes it for three frames. The controls use the answers and must stay out of model rankings. This small, scripted video checks the integration only.

## Common problems

| Symptom | Fix |
|---|---|
| Command unavailable | Activate the environment or run `python -m streambench` in place of `streambench`. |
| Missing fonts | Set `STREAMBENCH_FONTS` to the directory containing all four DejaVu files. |
| Output already exists | Pass a fresh directory with `--out`. Classic also skips already timed sessions, so start with a fresh root for changed models. |
| Different images or word labels | Match benchmark, fonts, Pillow and session count. Re-run both controls on the same machine. |
| Missing OpenCV | Install the video extra in the active environment. Classic JSON mask scoring needs only the base environment. |
| No labelled secret appearances | Use the Clean scorer for secret-free content. Classic requires an eligible private field. |
