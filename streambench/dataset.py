"""The package pins the exact bytes of every eligible video and annotation."""
from dataclasses import dataclass
from hashlib import file_digest
from pathlib import Path
import shutil
import os

from clean.scenes import SESSIONS

DEFAULT_REPO = "Igorblinkk/StreamBench"
CATALOG = Path(__file__).with_name("public.tsv")
TRACKS = {"classic": ("public", 400, 372), "street": ("irl-public", 60, 11)}
DEFAULT_ROOT = Path(os.getenv("STREAMBENCH_DATA", Path.home() / ".cache" / "streambench" / "1.1")).expanduser()


@dataclass(frozen=True)
class Asset:
    name: str
    size: int
    digest: str

    def verify(self, root):
        path = root / self.name
        if path.is_symlink() or path.parent.is_symlink():
            raise ValueError(f"Unexpected symlink at {path}")
        if not path.exists():
            return False
        if path.is_file() and path.stat().st_size == self.size:
            with path.open("rb") as src:
                if file_digest(src, "sha256").hexdigest() == self.digest:
                    return True
        raise ValueError(f"Checksum mismatch at {path}. Move that file aside before retrying.")


def inputs(track="all", quick=False):
    """Build paths from known public ID ranges, never from a remote directory."""
    catalog = {}
    for line in CATALOG.read_text().splitlines():
        name, size, digest = line.split()
        catalog[name] = Asset(name, int(size), digest)
    videos = {}
    for key, (folder, count, sample) in TRACKS.items():
        if track in ("all", key):
            ids = [sample] if quick else range(count)
            videos[key] = [f"{folder}/{folder}-{i:04d}" for i in ids]
    files = [catalog[stem + ext] for stems in videos.values() for stem in stems
             for ext in (".json", ".mp4")]
    sessions = SESSIONS[::10] if quick else SESSIONS
    return videos, sessions if track in ("clean", "all") else [], files


def fetch(root, files, repo, revision):
    try:
        from huggingface_hub import snapshot_download
        from huggingface_hub.errors import HfHubHTTPError
    except ImportError:
        raise ValueError("Install Hub support with python -m pip install '.[hub]'") from None
    root.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(root).free < sum(f.size for f in files):
        raise ValueError("Insufficient free space. Use --quick, --track, or another --data-dir.")
    try:
        snapshot_download(repo, repo_type="dataset", revision=revision, local_dir=root,
                          allow_patterns=[f.name for f in files], max_workers=4)
    except HfHubHTTPError as exc:
        raise ValueError(f"Could not fetch {repo} at {revision}. Check the dataset ID, "
                         "revision and network connection.") from exc


def prepare(args):
    videos, sessions, files = inputs(args.track, args.quick)
    count = len(files) // 2
    print(f"{count} videos with labels ({sum(f.size for f in files)/1e6:,.2f} MB) "
          f"+ {len(sessions)} locally generated Clean sessions", flush=True)
    if args.plan:
        if files:
            print(f"Local folder   {args.data_dir}")
            if not args.offline:
                print(f"Dataset source   https://huggingface.co/datasets/{args.repo} ({args.revision})")
        print("Plan only. No data downloaded.")
        return
    root = args.data_dir
    missing = [f for f in files if not f.verify(root)]
    if missing:
        if args.offline:
            raise ValueError(f"Missing {len(missing)} files in offline mode, including {missing[0].name}")
        if not args.repo:
            raise ValueError("Set STREAMBENCH_REPO or --repo OWNER/StreamBench, or supply "
                             "an existing --data-dir. Try --track clean without Hub access.")
        fetch(root, missing, args.repo, args.revision)
        for f in missing:
            if not f.verify(root):
                raise ValueError(f"Missing {f.name} after download. Check repository and revision.")
    if files:
        print(f"Verified SHA-256 for {len(files)} files under {root}", flush=True)
    return {k: [root / stem for stem in stems] for k, stems in videos.items()}, sessions
