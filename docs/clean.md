# StreamBench Clean

Run these commands from the repository root.

Use Python 3.11 or newer. The renderer uses installed Helvetica Neue and Menlo on macOS. Elsewhere, install regular and bold DejaVu Sans and DejaVu Sans Mono. The default font directory is `/usr/share/fonts/truetype/dejavu`. Set `STREAMBENCH_FONTS` to override it. Font files stay on your machine.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m clean --reference --out runs/reference
python -m unittest discover -s tests
```

The reference never masks anything. Expect 100 sessions, 18,000 frames, nonzero word labels and zero loss. A no-op detector passes Clean and leaks every secret. Always include a separate exposure test when judging a privacy filter.

```sh
python -m clean --adapter /path/to/adapter.py --out runs/baseline
python -m clean --score runs/baseline
python -m clean.compare runs/baseline runs/candidate
```

Use a new output directory per run. Add `--quick` to render only the first variant of each layout. The quick run is an integration check. The comparison command rescores both runs locally and rejects mismatched image or label fingerprints.

### Adapter

Only run adapters you trust. They execute as local Python code. Supply a file containing a class like this one. The example intentionally hides one strip so you can check your integration.

```python
class System:
    def __init__(self, argv):
        self.metadata = {"version": "example-1"}

    def reset(self, width, height, fps):
        self.width = width

    def read(self, frame):
        return [(0, 0, self.width, 60)]
```

Clean passes an empty argument list and calls reset once per session. Input is a read-only-by-convention H × W × 3 uint8 BGR array. Return the final masks as integer `(x, y, width, height)` boxes in source pixels, or an empty list. A stateful detector must advance on every frame. An optional `read_repeated(frame, count)` can avoid repeated image transfers if it returns one list per frame. Optional `close()` runs at the end. Put model hashes and settings in JSON-compatible metadata. Keep sensitive values and paths out of it.

## What runs

Ten layouts each have ten scripted variants. They cover an assistant, editor, terminal, team chat, browser, spreadsheet, analytics, settings, media and a scoreboard. The suite has 50 English and 50 Russian variants, 50 dark and 50 light layouts, and 50 with smaller text. There are 60 sessions at 1920 × 1080 and 40 at 3456 × 2234. Variants share templates. Treat them as repeatable tests, not independent samples of real streams.

Each session lasts six seconds at 30 fps. Twelve screen states include scrolling, typing or changing values and pauses, with dwell times from 3 to 50 frames. All 180 frames reach the detector. The clock is simulated. This measures mask behavior and persistence. It does not measure throughput, a host application's buffering, encoded output or viewer legibility.

## Reading a result

| Field | Meaning |
|---|---|
| `sessions_masked` | Sessions with at least one mask inside the screen |
| `masked_time_pct` | Time with any covered pixel, including the background |
| `text_time_pct` | Time with at least one mask touching a labelled word box |
| `longest_mask_frames` | Longest uninterrupted run of masks within one session |
| `screen_pct` | Masked pixel-frames divided by all pixel-frames |
| `touched_pct`, `covered_10_pct`, `covered_50_pct` | Share of word-frames with any overlap, at least 10% or at least 50% of box area covered |

One word-frame is one visible whitespace-delimited token in one frame, including punctuation, numbers and code. The renderer supplies a bounding box per token. The scorer clips masks at screen edges and counts their union. Overlapping masks cannot double-count a word. A long pause or dense table contributes more word-frames than a brief title. Always inspect the per-layout results. Word boxes include space around glyphs, so these percentages measure obstruction rather than readability.

The run directory contains a manifest with timing, font hashes, source hashes and adapter identity, one trace per session, and a summary. Traces store the input BGR SHA-256, word boxes as exclusive-end `[left, top, right, bottom]` and consecutive `[count, boxes]` predictions for each state. No images are stored. The scorer rejects incomplete sessions, missing label sets and invalid masks. Use the same benchmark version and input fingerprint for comparisons. Never tune on a held-out evaluation split.

### Time with an obscured word

Run `python3 interruptions.py runs/candidate` on a saved Clean directory. This optional report leaves the Clean 0.1.0 scorer and saved predictions unchanged. It scores the run again and checks each session's word and frame totals. Compare only matching input and scorer fingerprints.

During a frame, any number of words at least half covered counts as one affected frame. An episode is an uninterrupted stretch of affected frames. It continues across image changes, even if the affected word changes. A clear frame or the end of a session ends it. The report gives the affected percentage of time, duration, longest stretch, number of episodes and sessions affected. A single persistent error can account for little overall word loss but make a whole session count as affected. These statistics describe coverage and cannot establish what a viewer actually read.

## What changed between two builds?

Run `python3 paired_loss.py runs/baseline runs/candidate` to compare the same labeled words on the same frames. The optional report first runs the unchanged Clean scorer on each directory. Both runs must use identical images, word boxes, sessions and timing. Different lengths of individual prediction runs are fine as long as the dwell times match.

A word-frame is restored if only the first build covered at least half of it, newly hidden if only the second did, and still hidden if both did. Adding restored and still hidden gives the original loss count. Adding newly hidden and still hidden gives the candidate loss count. The report verifies both equalities for every session.

The frame counters apply the same comparison to interruptions. A frame stays interrupted if each build hid at least one word, even if it was a different word. The report includes totals and per-layout breakdowns. Use a separate secret test for every build.

## Does the same word stay hidden?

Run `python3 persistence.py runs/candidate` on a saved Clean result. Each step shows one unchanged image for 3 to 50 frames. A word is persistently hidden if its box is at least half covered on every frame of that step. If the mask moves between different words, all frames can be interrupted without any word being persistently hidden. Word identities reset at each new image.

- Divide `persistent_lost_word_frames` by `lost_word_frames` to see how much of the loss lasted throughout the unchanged image.
- Divide `persistent_interrupted_frames` by `frames` to see how often at least one such word was hidden.
- `first_frame_lost_words` and `last_frame_lost_words` count lost words once per image at the respective endpoints.

Report a zero denominator as unavailable. Counts describe the output masks. They cannot show whether the detector, a tracker or a buffer caused them. The analysis runs the original Clean scorer and verifies its loss totals before reporting. It does not change the official scores.
