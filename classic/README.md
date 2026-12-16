# StreamBench Classic

This directory contains the original secret-exposure scoring tools. It requires a separately obtained, labelled StreamBench split. Clean runs independently and generates its own inputs.

For mask predictions, put a JSON file for each session in the results directory. Each mask has a first frame, exclusive end, x, y, width and height in input pixels. Frame numbering starts at zero. The optional shown list identifies the frames that reached the output.

```json
{"masks": [[0, 4, 10, 30, 80, 16]]}
```

```sh
python3 classic/score.py path/to/split path/to/predictions --out report.json
```

For videos, install OpenCV with `python3 -m pip install opencv-python`. Use one MP4 per session with matching IDs. The scorer estimates whether characters remain visible. Read the module docstring for rules and limits. For the separate software timing simulation, use `python3 classic/measure.py --help`. The simulation does not measure a streaming application's actual output.

The benchmark averages leak rates across types of secret. Also report the raw leaked count and the number of eligible appearances. An annotation category that is absent contributes no weight to the combined score. The command line marks missing visibility categories as unmeasured (null in JSON). When importing this module, use labelled_report for the same behavior. The original report function remains available for compatibility. Never use Classic to give a privacy score to a session with no secrets.

Run `python3 classic/check_score.py path/to/split` for the video and mask sanity checks. They require an H.264 encoder and a representative split including both secrets and ordinary text.

## Count every annotated ordinary track

From the repository root, compare two complete mask timelines for the same labelled clips.

```sh
python3 -m classic.all_text path/to/split path/to/before path/to/after
```

Use `--sessions clip_a clip_b` for an explicit subset. The hashes for each session identify the labels, earlier trace and later trace in that order. Only counts, IDs and hashes are returned. This diagnostic leaves the original score unchanged.

Classic samples up to 120 ordinary tracks per category and usually skips tracks shorter than three frames. This check includes all durations. A track-frame is one labelled rectangle on one frame. Multiple rectangles can belong to the same word or item. A rectangle counts as hidden if the union of masks covers at least half its area. The `all` section also counts frames with one or more hidden rectangles, once per frame with any ordinary annotation. Switching which rectangle disappears can produce both a new loss and a restoration without changing the frame total.

Divide `track_frames_after` by `track_frames_observations` for the later loss rate. The `new` and `restored` counts compare the same observations. Missing categories are null. Clips with no labelled ordinary text cannot establish a zero error rate. An empty mask list represents an entirely visible timeline. A trace omitting frames from `shown` is ineligible. Use the original scorer separately for secret exposure.

## Check partial exposure

```sh
python3 -m classic.fragments path/to/split path/to/before path/to/after
```

This companion diagnostic accepts the same complete mask files and optional `--sessions` subset. It keeps Classic's appearance eligibility and geometric coverage rules. An appearance counts if any character cell falls below the coverage threshold on any frame. Characters can accumulate across frames. QR codes use Classic's area rule. The output includes no secret values.

`before` and `after` count affected appearances. `new` counts previously intact appearances that lose protection. `longer` counts increases in the longest consecutive readable run, including newly affected appearances. `max_run` is the longest such run after the change. One exposed character can matter even when Classic and its short-secret rule both report zero leaks. The diagnostic measures geometric exposure. It cannot establish what a viewer could actually transcribe.
