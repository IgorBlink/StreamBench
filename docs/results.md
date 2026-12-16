# Results

## StreamBench 1.1

[Download scores](results/streambench-1.1.csv) · [Scoring rules](scoring.md) · [Baseline runs](baselines.md)

The Blink team reports **99.6/100** on StreamBench 1.1. The seven comparison systems were evaluated on 21 Classic and 30 Street clips.

| System | Score / 100 |
|---|---:|
| Blink | 99.6 |
| GLiNER2 + OCR | 35.4 |
| NVIDIA GLiNER-PII + OCR | 35.2 |
| OpenAI Privacy Filter + OCR | 31.3 |
| OCR rules | 25.9 |
| Microsoft Presidio + OCR | 16.1 |
| Video Redactor | 15.6 |
| OBS YTSucks + OCR | 12.0 |

The [CSV](results/streambench-1.1.csv) lists each source and the available evaluation details. The 51-clip runs pool 1,271 secret appearances. Clean is scored separately.

## Classic

![Classic offline comparison across 19 configurations](assets/classic.svg)

[Full precision CSV](results/classic.csv) · [Scoring rules](scoring.md)

All 19 configurations cover the same 21 hidden clips and 518 appearances. The fixed shortlist contains seven clips from each of three games. Scores refer to the offline policy. The best point estimate, 74.48 for Guard Light, is close to Guard at 74.31. Their respective 95% intervals are 65.5–85.2 and 65.3–85.3. The archive does not resolve a winner between them. More than one in four appearances leaked for each system by raw count.

## Street

![Street offline comparison across 13 configurations](assets/street.svg)

[Full precision CSV](results/street.csv)

The 13 rows cover 30 hidden street clips and 753 eligible appearances. Guard Light exposed 92 and Guard exposed 94. This task measures readable location clues in camera motion. Compare systems within a track. Street scores have different content and visibility categories from Classic.

## Clean

![Word loss and interruption rates for the installed and development builds](assets/clean.svg)

[Counts, paired changes and input fingerprint](results/clean.json)

| Measure | Installed 0.1.0 | Development 10.3 |
|---|---:|---:|
| Word-frames at least half covered / 3,403,550 | 248,119 | 18,265 |
| Interrupted frames / 18,000 | 11,855 | 6,720 |
| Interrupted seconds / 600 | 395.17 | 224.00 |

The two builds used identical inputs, word boxes and the same Clean scorer. Comparing individual words found 234,680 recoveries, 4,826 new losses and 13,439 words still lost, counted per frame. Comparing frames found 6,022 interruptions cleared, 887 new interruptions and 5,833 frames still interrupted. Sessions reuse templates, so 3.4 million word-frames do not constitute independent trials.

## Reading the tables

The CSV includes the score, its 95% interval, raw exposures, leak rate by type, count open for at least 200 ms, visibility components, smoothness and the original report digest. The chart intervals are the 2.5th and 97.5th percentiles over 200 clip-level bootstrap samples with replacement. Raw leak counts and the category-weighted rate answer different questions. Blank visibility fields indicate missing categories.

Each chart uses the aggregate reports of mask-based runs. Before export, we verified that the prediction files covered the same clips within each comparison. The tests check the score formula against the exported values. They do not repeat inference. The CSV contains no individual predictions or hidden labels. The original report digest identifies a file if available to an authorized reviewer.

### Configuration notes

| Family | What was evaluated |
|---|---|
| Heka Guard, Guard Light, Heka Model 0.25 | Earlier in-house configurations. Guard Light uses reduced model resources. The later 10.3 build is separate. |
| Blur | Three levels of filtering applied offline. The oracle supplied with labelled text locations is excluded. |
| GLiNER2, NVIDIA GLiNER-PII, OpenAI Privacy Filter | Text models on shared Apple Vision OCR. Revisions `bb79244`, `bd23e8e` and `7ffa9a0` respectively. Results include OCR errors. |
| OCR + rules, Presidio, Gitleaks rules, obs-ytsucks | Rules or text classification over OCR. The OBS plugin's detector ran outside the host. |
| Password Detector, Secret Leak Detector, cbx-secrets-17m | Specialized text filters for a narrower set of secrets. Revisions `3e552ec`, `1492d37` and `41b1ed0`. |
| Qwen3-VL-8B | Instruct revision `0c351dd` with a fixed prompt, full frames and temperature zero. No live speed comparison. |
| Screenpipe | Picture detector `6f7475f` over each full frame and its quarters. Parallel work affected timing, so only offline results are shown. |
| Video Redactor | A recording editor that can look ahead. It was evaluated offline and cannot be assumed to work in real time. |

### Check the figures

From the repository root, run `python tools/figures.py --check` to verify that the figures match the saved data and artwork. The command `python -m unittest discover -s tests -p test_results.py` recomputes the composite scores and paired counts. To regenerate the SVGs from the aggregate files, run `python tools/figures.py`.
