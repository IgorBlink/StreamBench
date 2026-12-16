"""Run one adapter on the selected sessions. Keep scores separate by track."""
from hashlib import sha256
import json
from pathlib import Path
import platform

import numpy as np
import PIL

import interruptions
from classic import fragments, score
from clean import metrics, run
from clean.adapters import open_system
from streambench import dataset


def save(path, report):
    path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


def video_track(system, stems, out):
    from classic import measure

    rows, latencies = [], []
    for index, stem in enumerate(stems, 1):
        reads, frames, fps = measure.read_all(system, stem.with_suffix(".mp4"))
        latencies.extend(ms for _, ms, _ in reads)
        status = measure.save("offline", stem.name, reads, frames, fps, out)
        print(f"{index}/{len(stems)} {status}", flush=True)
        row = score.one((str(stem.with_suffix(".json")), str(out / "offline")))
        if "error" in row:
            raise ValueError(f"{stem.name}: {row['error']}")
        rows.append(row)
    report = score.labelled_report(rows)
    report["any_fragment"] = fragments.count(rows)
    report["read_ms_mean"] = float(np.mean(latencies))
    report["read_ms_max"] = max(latencies)
    report["read_ms_p95"] = float(np.percentile(latencies, 95))
    report["session_ids"] = [r["id"] for r in rows]
    save(out / "summary.json", report)
    return {k: report[k] for k in ("sessions", "leaked", "any_fragment", "appearances",
                                      "score", "read_ms_p95", "read_ms_mean", "read_ms_max")}


def clean_track(system, sessions, out, identity):
    run.collect(system, sessions, out, identity)
    report = metrics.score(out)
    save(out / "summary.json", report)
    events = interruptions.evaluate(out)
    save(out / "interruptions.json", events)
    return dict(sessions=len(sessions), inputs_sha256=report["inputs_sha256"],
                covered_50_pct=report["total"]["covered_50_pct"],
                interrupted_pct=events["total"]["affected_pct"])


def evaluate(args):
    if args.out.exists() or args.out.is_symlink():
        raise ValueError(f"Choose a fresh --out directory. {args.out} already exists.")
    if args.model and not args.model.is_file():
        raise ValueError(f"Missing adapter file {args.model}")
    if args.track != "clean":
        try:
            import cv2
        except ImportError:
            raise ValueError("Install video support with python -m pip install '.[full]'") from None
    prepared = dataset.prepare(args)
    if args.plan:
        return
    videos, sessions = prepared
    results = {}
    environment = dict(python=platform.python_version(), platform=platform.system(),
                       architecture=platform.machine(), numpy=np.__version__, pillow=PIL.__version__)
    if videos:
        environment["opencv"] = cv2.__version__
    args.out.mkdir(parents=True)
    with open_system(args.model) as (system, identity):
        provenance = dict(adapter=identity, environment=environment, quick=args.quick,
                          detector=getattr(system, "metadata", {}),
                          public_catalog_sha256=sha256(dataset.CATALOG.read_bytes()).hexdigest(),
                          classic_scorer_sha256=run.file_hash(Path(score.__file__)),
                          clean_scorer_sha256=run.file_hash(Path(metrics.__file__)))
        save(args.out / "manifest.json", provenance)
        for key, stems in videos.items():
            results[key] = video_track(system, stems, args.out / key)
        if sessions:
            results["clean"] = clean_track(system, sessions, args.out / "clean", identity)
    save(args.out / "summary.json", dict(**provenance, tracks=results))
    print("\nQuick check" if args.quick else "\nFull selected tracks")
    for key, row in results.items():
        if key == "clean":
            print(f"Clean     {row['covered_50_pct']:.3f}% word loss, "
                  f"{row['interrupted_pct']:.2f}% interrupted frames")
        else:
            print(f"{key.title():10}{row['score']:.2f}/100 offline, "
                  f"{row['leaked']}/{row['appearances']} half exposed, "
                  f"{row['any_fragment']}/{row['appearances']} any fragment, "
                  f"{row['read_ms_p95']:.2f} ms p95, "
                  f"{row['read_ms_max']:.2f} ms max per read")
    print(args.out / "summary.json")
