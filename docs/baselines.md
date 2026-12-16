# Reproduce and compare baselines

These runs answer a practical question. How much useful text will the viewer lose when a filter tries to protect more secrets?

Each run uses the same two development videos and ten locally rendered screens. Use the quick run to check your integration. The [archived leaderboard](results.md) uses a different split.

| Filter | Classic exposed | Street exposed | Clean word loss | Interrupted frames |
|---|---:|---:|---:|---:|
| [No masks](../streambench/baselines/reference.json) | 30/30 | 38/38 | 0.000% | 0.00% |
| [Top band](../streambench/baselines/top-band.json) | 30/30 | 38/38 | 4.961% | 100.00% |
| [Text regions](../streambench/baselines/text-regions.json) | 9/30 | 35/38 | 67.258% | 100.00% |
| [Tesseract and rules](../streambench/baselines/tesseract.json) | 30/30 | 38/38 | 4.495% | 71.61% |

Text regions protected 21 of 30 appearances on the screen clip. That same filter obscured 209,871 of 312,037 ordinary word-frames on Clean. Tesseract obscured 14,025 and still exposed every secret appearance on these two videos. A detector can find a value after its first frame and still leave an exposure.

The table uses Classic’s half-exposure rule. Video reports also count appearances with **any exposed character**. Text regions exposed at least half of 35 Street appearances, but 36 showed a fragment. The other quick exposure counts were the same under both rules. The additional count leaves the original score unchanged.

## Run from the installed package

Follow the [setup and data guide](public.md) first. Use a fresh output folder for each command. The package bundles the adapters and expected results.

```sh
streambench evaluate --quick --reference --out runs/nothing
streambench evaluate --quick --baseline top-band --out runs/band
streambench evaluate --quick --baseline text-regions --out runs/regions
streambench compare runs/nothing runs/regions
streambench verify runs/regions
```

For the OCR baseline, install Tesseract and its English language data. Check that the executable is on your path.

```sh
tesseract --version
tesseract --list-langs
streambench evaluate --quick --baseline tesseract --out runs/ocr
streambench compare runs/ocr runs/regions
streambench verify runs/ocr
```

## What each filter does

- The no-mask control leaves every pixel visible. It must expose every eligible secret and pass Clean.
- [Top band](../streambench/baselines/top_band.py) always covers the top tenth of the input. It tests rectangle coordinates and false-positive accounting.
- [Text regions](../streambench/baselines/text_regions.py) finds groups of high-contrast edges with OpenCV. It has no learned weights and no way to decide whether a detected word is private.
- [Tesseract](../streambench/baselines/tesseract_rules.py) reads the first input and every 30th read thereafter. It holds the latest masks between reads. It uses sparse text mode and masks words matching a short number, an email address or an IPv4-like string. The detector receives no labels.

## What a match means

The recorded environment used Python 3.11.9 on Apple silicon, macOS system fonts and Tesseract 5.5.4 with English data and one OCR thread. The linked records include input identifiers, mask fingerprints, software versions and font hashes. The OCR record includes the language data hash. To match the recorded Python environment, use these versions in your virtual environment.

```sh
python -m pip install numpy==2.4.6 Pillow==13.0.0 opencv-python==5.1.0.95 huggingface-hub==1.33.0
```

`streambench verify` checks a complete three-track quick run against the bundled record. It compares the environment, adapter and scorer fingerprints, video mask hashes, scores, exposure counts, Clean input hash and aggregate losses. Different fonts, OCR weights, operating systems or decoding libraries can produce a mismatch. In that case, run both filters locally on the same inputs and use `streambench compare`. The comparison checks the track selection, input IDs and scorer fingerprints before showing changes. The unit `pp` means percentage points.

Live timings vary and are excluded from exact verification. The 95th percentile of read time can miss expensive OCR calls made every 30 reads. Inspect the maximum and mean as well.

## Compare your own changes

```sh
streambench evaluate --quick --model first.py --out runs/first
streambench evaluate --quick --model second.py --out runs/second
streambench compare runs/first runs/second
```

Remove `--quick` from both evaluations for all 560 sessions. Record the adapter settings and weight hash in `System.metadata`. Keep quick checks and controls separate from model rankings. The Blink-4.3M measurements use private builds and cannot be reproduced with this package.
