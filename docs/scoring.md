# How scoring works

## Classic and Street

The [scorer](../classic/score.py) gives a score from 0 to 100. Higher is better.

```text
score = 100 × (1 − leak rate) × visibility × smoothness
```

**Exposure.** A secret appearance is one continuous display of a value. The scorer merges short gaps of up to half a second. For rectangle predictions, a character is considered open when coverage of its cell falls below 70%. QR codes have a separate 35% area threshold. An appearance becomes eligible if at least half of the value is labelled. It counts as leaked when at least half of its characters are exposed across the appearance.

A viewer can pause a video. Even if different halves are exposed at different times, the viewer can reconstruct the value. Reporting only leaks lasting 200 milliseconds would miss that case. The report includes a separate count of appearances exposed for at least that long.

The score averages leak rates across secret types. The raw count gives each appearance a single vote. Always report both. For example, Guard Light exposed 132/518 appearances (25.5%). Its rate averaged across secret types was 20.8%.

**Any fragment.** The package reports `any_fragment` beside `leaked` in each video track. The former counts every eligible appearance where at least one character cell is open, including appearances counted by the half rule. Divide by `appearances` to get the rate. The companion [paired diagnostics](../classic/README.md#check-partial-exposure) can compare two complete mask timelines without the model. This geometry check cannot establish exactly what a viewer could read in a compressed recording.

**Strict short-secret check.** The separate strict result also counts three consecutive exposed characters for selected PINs, passwords, verification codes and related values. For a shorter value the whole value counts. This check does not change the composite score.

**Visibility.** The scorer averages the visible share of look-alikes, ordinary labelled text and game imagery. It omits absent text categories. The Street set lacks a separate ordinary-text class. The command line reports that class as unmeasured.

**Smoothness.** The mask scorer uses the proportion of source frames shown relative to the source rate, capped at 30 fps. Without a `shown` list, the scorer assumes that all frames were shown. Offline mask results alone cannot establish live throughput.

For submitted MP4 output the scorer estimates visibility from image edges and timing. It samples up to 40 pieces per appearance and handles camera movement separately. This approximation can disagree with human readability. If both formats exist for a session, JSON predictions take precedence.

## Live timing

The [runner](../classic/measure.py) reads changed frames at up to 30 Hz by default, carries the previous prediction forward and records wall time. It outputs four predictions for each clip.

| Folder suffix | Display policy |
|---|---|
| No suffix | Every selected read completes before the corresponding frame is scored |
| `-live-show` | Show frames immediately and apply the latest completed result |
| `-live-wait` | Wait for the filter and drop frames that arrive during a read |
| `-live-buffer` | Delay output by one second, allow 250 ms of lookahead and retain covers for 250 ms |

Live simulations model one worker. Running other workloads changes measured timings. Always identify the timing policy beside a score.

## Clean

A word-frame is one visible token box in one displayed frame. The scorer clips rectangles to the screen and takes their union. A word is lost when at least half its area is covered. An interrupted frame loses at least one word, no matter how many were visible. A word that stays hidden for an entire unchanged image counts toward persistence. The same token may therefore create a sustained interruption even while aggregate loss is low.

[Full metric reference](clean.md) · [Coverage implementation](../clean/metrics.py) · [Interruptions](../interruptions.py) · [Persistence](../persistence.py)
