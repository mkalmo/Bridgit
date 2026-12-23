# Bridgit in Python

A port of the C# `BridgeBidder` library. See [PLAN.md](PLAN.md).

## Development

    python3 -m venv .venv
    .venv/bin/pip install -e '.[dev]'
    .venv/bin/pytest

## Reference data

The port is compared with the C# library at the commit pinned in
`tools/reference/build.sh`. Creating data needs Docker; running the tests does not.

    tools/reference/build.sh                              # build the C# tool
    .venv/bin/python tools/generate_reference.py sample   # tests/parity/data/
    .venv/bin/python tools/generate_reference.py games    # tests/pbn/data/
    .venv/bin/python tools/generate_reference.py pbn      # data/, and C#'s failed checks
    .venv/bin/python tools/generate_reference.py deals 10000 2000
    .venv/bin/python tools/check_cli.py                   # against bridgit:local
    .venv/bin/python tools/compare.py data/*.jsonl.gz     # Python against C#

Each line of a reference file is one deal: the four evaluated hands and, for
every call, the rules considered with their outcomes, the call's annotations and
descriptions, the four public hand summaries and both pair states.
