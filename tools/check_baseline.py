"""Compatibility entry point for the original baseline command."""
from argparse import ArgumentParser
from pathlib import Path

from streambench.verify import verify

if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    try:
        verify(parser.parse_args().run)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
