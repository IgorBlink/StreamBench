"""Build the PyPI archives with reproducible timestamps and permissions."""

import gzip
import os
from pathlib import Path
import tarfile
import tempfile
import zipfile

from setuptools import build_meta


def normalize_sdist(source: Path, target: Path) -> None:
    epoch = int(os.environ["SOURCE_DATE_EPOCH"])
    with (
        tarfile.open(source, "r:gz") as archive,
        target.open("xb") as raw,
        gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=epoch) as gz,
        tarfile.open(mode="w", fileobj=gz) as result,
    ):
        for member in archive:
            if not (member.isfile() or member.isdir()):
                raise ValueError(f"Unexpected archive entry: {member.name}")
            member.mode = 0o755 if member.isdir() else 0o644
            member.uid = member.gid = 0
            member.uname = member.gname = ""
            member.mtime = epoch
            member.pax_headers = {}
            result.addfile(
                member, archive.extractfile(member) if member.isfile() else None
            )


def normalize_wheel(source: Path, target: Path) -> None:
    with zipfile.ZipFile(source) as archive, zipfile.ZipFile(target, "x") as result:
        for member in archive.infolist():
            member.external_attr = 0o100644 << 16
            result.writestr(member, archive.read(member))


if __name__ == "__main__":
    output = Path("dist")
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        sdist = build_meta.build_sdist(tmp)
        wheel = build_meta.build_wheel(tmp)
        normalize_sdist(Path(tmp) / sdist, output / sdist)
        normalize_wheel(Path(tmp) / wheel, output / wheel)
