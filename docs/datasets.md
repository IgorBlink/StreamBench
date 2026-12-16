# Datasets and access

StreamBench includes 690 videos and 100 locally rendered Clean sessions. The [development split on Hugging Face](https://huggingface.co/datasets/Igorblinkk/StreamBench) includes 460 videos, their labels and the Clean schedule. We hold back 230 clips to measure performance on unfamiliar scenes. Keep evaluation data out of model training.

| Track | Public split | Hidden split | Total | Duration |
|---|---:|---:|---:|---:|
| Classic | 400 | 200 | 600 | 402.2 min |
| Street (IRL) | 60 | 30 | 90 | ~53 min |
| Clean | 100 | 0 | 100 | 10 min |
| Total | 560 | 230 | 790 | ~7 h 45 min |

Use the [development split guide](public.md) for downloads, offline use and adapter setup.

## Classic

Clips last 30–45 seconds. They combine synthetic gameplay, window switches, messages, typing and popups at 30 or 60 fps. Each clip has matching character-level annotations. The collection contains 831,374 frames and 17,894 secret appearances, including 13,081 on the public split and 4,813 on the hidden split. Sixty clips have no secrets. The collection spans 720p through 4K, including ultrawide layouts.

The public split uses eight games and 13 languages. The hidden split introduces three different games, unfamiliar windows, fonts and additional languages. The training generator shares some visual templates with the public split. Reserve unseen scenes to evaluate generalization.

The 40-clip public and 21-clip hidden shortlists are subsets. The [offline comparison](results.md) uses the latter. The synthetic clip built by [make_clip.py](../examples/make_clip.py) is an extra integration test.

## Street

The camera pans and zooms over street panoramas with synthetic signs. Labels cover street names, house numbers, stops, buildings, address lines and intercom names. Ordinary shop signs, prices and route numbers should remain readable. The public and hidden splits use different panoramas. The reported hidden comparison contains 753 eligible appearances in 30 clips.

## Clean

Ten layouts cross ordinary applications, languages, themes, scale and text size. All 100 sessions render locally using [the generator](../clean/scenes.py). A six-second session has 12 image states held for 3–50 frames each. Repeated pictures count because viewers experience the entire pause. Use [the Clean guide](clean.md) for details.

## What stays separate

The repository contains aggregate tables only for previously measured systems. Private labels, reserved clips, raw predictions, model files and training data stay outside the repository. Development fixtures for label swaps, dense tables, experimental hard cases and encoded OBS output also stay outside the 790-session inventory. The full Classic and Street results cannot be independently regenerated from this checkout alone.
