"""Copies the bidder into an app, as the package `bidding`.

    python tools/deploy.py ../other/dds

The app's bidding/ folder is replaced by the runtime code, spec/api.md, LICENSE and VERSION,
which names the commit. Nothing is committed in the app. The script stops if this
repository or the app's bidding/ has uncommitted changes, or if a test fails.
"""

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "src" / "bridgit"
PACKAGE = "bidding"
# Only where it names the package: imports, "python -m" and dotted names.
_PACKAGE_NAME = re.compile(r"(?<=from )bridgit\b|(?<=import )bridgit\b|(?<=-m )bridgit\b|\bbridgit(?=\.\w)")


def build(target, version):
    """Replaces the folder `target` with a copy of the package."""
    if target.exists():
        shutil.rmtree(target)
    for path in sorted(SOURCE.rglob("*.py")):
        _copy(path, target / path.relative_to(SOURCE))
    _copy(ROOT / "spec" / "api.md", target / "api.md")
    shutil.copyfile(ROOT / "LICENSE", target / "LICENSE")
    (target / "VERSION").write_text(f"{version}\n", encoding="utf-8")


def _copy(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    text = source.read_text(encoding="utf-8")
    target.write_text(_PACKAGE_NAME.sub(PACKAGE, text), encoding="utf-8")


def _git(folder, *args):
    result = subprocess.run(["git", "-C", folder, *args], capture_output=True, text=True)
    if result.returncode:
        sys.exit(f"error: {result.stderr.strip()}")
    return result.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description="Copy the bidder into an app.")
    parser.add_argument("app", type=Path, help="the app's repository")
    app = parser.parse_args().app.resolve()
    target = app / PACKAGE

    if not app.is_dir() or Path(_git(app, "rev-parse", "--show-toplevel")) != app:
        sys.exit(f"error: {app} is not the root of a git repository")
    if app == ROOT:
        sys.exit("error: that is this repository")
    if _git(ROOT, "status", "--porcelain"):
        sys.exit("error: commit the changes in this repository first")
    if _git(app, "status", "--porcelain", "--", PACKAGE):
        sys.exit(f"error: {target} has uncommitted changes")
    if subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT).returncode:
        sys.exit("error: the tests fail, nothing was copied")

    build(target, _git(ROOT, "log", "-1", "--format=%H %cs"))
    print(_git(app, "status", "--short", "--", PACKAGE) or "Nothing changed.")
    print(f"Review it in {app}: git diff {PACKAGE}/api.md shows the interface changes.")


if __name__ == "__main__":
    main()
