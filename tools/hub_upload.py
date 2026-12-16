"""Check the public payload locally. Only --upload-private writes to the Hub."""
import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path

from clean import VERSION
from clean.scenes import DWELL, FPS, SESSIONS
from streambench.dataset import CATALOG, inputs


def payload(root):
    _, _, files = inputs()
    if len(files) != 920 or len(SESSIONS) != 100:
        raise ValueError("Expected 460 annotated videos and 100 generated sessions")
    for item in files:
        if not item.verify(root):
            raise ValueError(f"Missing {item.name}")
    # Only paths derived from the two exact public ID ranges can enter the upload.
    # Never enumerate the source root. It may also contain reserved inputs.
    content = {item.name: root / item.name for item in files}
    schedule = dict(renderer=VERSION, fps=FPS, dwell=DWELL, sessions=SESSIONS)
    content["clean/sessions.json"] = (json.dumps(schedule, indent=2) + "\n").encode()
    content["public.tsv"] = CATALOG.read_bytes()
    content["README.md"] = (Path(__file__).resolve().parents[1] / "docs/huggingface.md").read_bytes()
    return content


def check_remote(api, repo, content):
    """Reject public repos, extra data and divergent files before any commit."""
    info = api.repo_info(repo_id=repo, repo_type="dataset", files_metadata=True)
    if info.private is not True:
        raise ValueError("Expected a private Hugging Face dataset")
    pending = dict(content)
    for entry in info.siblings or []:
        name = entry.rfilename
        if name == ".gitattributes":
            continue
        if name not in pending:
            raise ValueError(f"Unexpected remote file {name}")
        src = pending.pop(name)
        data = src.read_bytes() if isinstance(src, Path) else src
        if entry.lfs:
            matches = sha256(data).hexdigest() == entry.lfs.sha256
        else:
            matches = sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == entry.blob_id
        if not matches:
            raise ValueError(f"Remote content differs for {name}")
    return info.sha, pending


def upload(api, repo, content):
    from huggingface_hub import CommitOperationAdd

    api.create_repo(repo_id=repo, repo_type="dataset", private=True, exist_ok=True)
    parent, pending = check_remote(api, repo, content)
    entries = list(pending.items())
    for start in range(0, len(entries), 50):
        batch = entries[start:start + 50]
        if api.repo_info(repo_id=repo, repo_type="dataset").private is not True:
            raise ValueError("Dataset visibility changed. Stopping upload.")
        ops = [CommitOperationAdd(path_in_repo=k, path_or_fileobj=v) for k, v in batch]
        result = api.create_commit(repo_id=repo, repo_type="dataset", operations=ops,
                                   parent_commit=parent, num_threads=2,
                                   commit_message=f"Add StreamBench inputs through {batch[-1][0]}")
        parent = result.oid
        print(f"Verified private destination, committed {len(ops)} files at {parent}", flush=True)
    revision, remaining = check_remote(api, repo, content)
    if remaining:
        raise ValueError(f"Missing {len(remaining)} remote files")
    print(f"Verified {repo} at {revision}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Root with public/ and irl-public/ subdirectories")
    parser.add_argument("--upload-private", metavar="OWNER/DATASET", help="Private destination only")
    args = parser.parse_args()
    content = payload(args.root)
    size = sum(src.stat().st_size if isinstance(src, Path) else len(src) for src in content.values())
    print(f"{len(content)} files, {size:,} bytes. Catalog SHA-256 {sha256(content['public.tsv']).hexdigest()}")
    if args.upload_private:
        from huggingface_hub import HfApi
        upload(HfApi(endpoint="https://huggingface.co", token=True), args.upload_private, content)
    else:
        print("Dry run. No Hub calls made.")


if __name__ == "__main__":
    main()
