"""Runs the C# reference tool in a container and reads and writes its output."""

import gzip
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
BUILD = ROOT / "tools" / "reference" / "build"
RUNTIME_IMAGE = "mcr.microsoft.com/dotnet/runtime:8.0"


def _run(args, mounts=(), stdin=""):
    if not (BUILD / "reference.dll").exists():
        raise SystemExit("Reference tool not built. Run tools/reference/build.sh first.")
    command = ["docker", "run", "--rm", "-i", "--network", "none", "-v", f"{BUILD}:/app:ro"]
    for source, target in mounts:
        command += ["-v", f"{source}:{target}:ro"]
    command += [RUNTIME_IMAGE, "dotnet", "/app/reference.dll", *args]
    done = subprocess.run(command, input=stdin, capture_output=True, text=True, encoding="utf-8", check=True)
    return [json.loads(line) for line in done.stdout.splitlines()]


def bid_deals(deals):
    return _run([], stdin="".join(json.dumps(d) + "\n" for d in deals))


def bid_pbn(directory):
    return _run(["pbn", "/pbn"], mounts=[(Path(directory).resolve(), "/pbn")])


def write(path, records):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in records)
    # A fixed mtime keeps the file identical when the content has not changed.
    path.write_bytes(gzip.compress(text.encode("utf-8"), mtime=0))


def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]
