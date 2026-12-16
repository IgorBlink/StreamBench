"""Verify StreamBench data and evaluate a local privacy filter."""
import argparse
import os
from pathlib import Path

from clean import metrics, run, scenes
from clean.adapters import open_system
from streambench import dataset, __version__
from streambench.baselines import ADAPTERS
from streambench.demo import timing_demo


def data_options(cmd):
    cmd.add_argument("--track", choices=("all", "classic", "street", "clean"), default="all")
    cmd.add_argument("--quick", action="store_true", help="One video per track and ten Clean sessions")
    cmd.add_argument("--data-dir", type=Path, default=dataset.DEFAULT_ROOT, help="Local dataset root")
    cmd.add_argument("--repo", default=os.getenv("STREAMBENCH_REPO", dataset.DEFAULT_REPO), help="Hub dataset OWNER/NAME")
    cmd.add_argument("--revision", default=os.getenv("STREAMBENCH_REVISION", "main"))
    cmd.add_argument("--offline", action="store_true", help="Require all files locally")
    cmd.add_argument("--plan", action="store_true", help="Print counts and size without fetching")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="streambench", description=__doc__)
    parser.add_argument("--version", action="version", version=f"StreamBench {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    verify = commands.add_parser("verify", help="Check a quick run against its recorded baseline")
    verify.add_argument("run_dir", type=Path)
    compare = commands.add_parser("compare", help="Show score and word loss changes on the same inputs")
    compare.add_argument("before", type=Path)
    compare.add_argument("after", type=Path)
    download = commands.add_parser("download", help="Fetch and verify the public split")
    data_options(download)
    evaluate = commands.add_parser("evaluate", help="Fetch and score one adapter across tracks")
    data_options(evaluate)
    model = evaluate.add_mutually_exclusive_group(required=True)
    model.add_argument("--model", "--adapter", type=Path, help="Trusted Python file defining System")
    model.add_argument("--baseline", choices=ADAPTERS, help="Run an adapter included with the package")
    model.add_argument("--reference", action="store_true", help="Never mask anything")
    evaluate.add_argument("--out", type=Path, default=Path("runs/evaluation"))
    demo = commands.add_parser("demo", help="Score a one-frame leak and ten zero-secret sessions")
    demo.add_argument("--out", type=Path, default=Path("runs/demo"))
    test = commands.add_parser("run", help="Evaluate Clean on 100 synthetic sessions")
    source = test.add_mutually_exclusive_group(required=True)
    source.add_argument("--adapter", type=Path, help="Trusted local Python file with class System")
    source.add_argument("--reference", action="store_true", help="Use the no-mask control")
    test.add_argument("--quick", action="store_true", help="Only one variant of each layout")
    test.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command in ("verify", "compare"):
        from streambench.compare import compare as compare_runs
        from streambench.verify import verify as verify_run
        try:
            if args.command == "verify":
                verify_run(args.run_dir)
            else:
                compare_runs(args.before, args.after)
        except (ValueError, OSError, KeyError) as exc:
            parser.error(f"Expected complete evaluation results. {exc}")
        return
    if args.command == "evaluate" and args.baseline:
        args.model = ADAPTERS[args.baseline]
    if args.command in ("download", "evaluate"):
        from streambench.evaluate import evaluate as run_evaluation
        try:
            if args.command == "download":
                dataset.prepare(args)
            else:
                run_evaluation(args)
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
        return
    if args.out.exists() or args.out.is_symlink():
        parser.error("Output already exists. Choose a fresh --out directory.")
    out = args.out
    if args.command == "demo":
        timing_demo(out / "classic")
        out = out / "clean"
        print("Clean example · the no-mask control should have zero loss")
    sessions = scenes.SESSIONS[::10] if args.command == "demo" or args.quick else scenes.SESSIONS
    with open_system(getattr(args, "adapter", None)) as (model, identity):
        run.collect(model, sessions, out, identity)
    metrics.report(out)
