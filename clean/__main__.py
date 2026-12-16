"""Generate a run or rescore a saved run."""
import argparse
from pathlib import Path

from .adapters import open_system
from .run import collect
from .scenes import SESSIONS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--adapter", type=Path, help="Trusted local Python detector")
    action.add_argument("--reference", action="store_true", help="Run the no-masks reference")
    action.add_argument("--score", type=Path, help="Score an existing trace folder")
    parser.add_argument("--out", type=Path, help="New directory for traces and results")
    parser.add_argument("--quick", action="store_true", help="One session per layout")
    args = parser.parse_args()
    if args.score:
        if args.out or args.quick:
            parser.error("--score takes a trace folder alone")
    else:
        if not args.out or args.out.exists():
            parser.error("--out must be a new directory")
        with open_system(args.adapter) as (system, identity):
            collect(system, SESSIONS[::10] if args.quick else SESSIONS, args.out, identity)
    from .metrics import report
    report(args.score or args.out)


if __name__ == "__main__":
    main()
