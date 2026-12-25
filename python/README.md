# Bridgit in Python

A port of the C# `BridgeBidder` library. It makes the same calls with the same
notes; see [PLAN.md](PLAN.md). Python 3.12 or later, nothing else at runtime.

## Command line

    pip install .
    python -m bridgit bid --deal "N:T963.QT7.A4.QJT7 J.AK62.KT652.532 AQ842.J4.98.K986 K75.9853.QJ73.A4" --vulnerable NS
    python -m bridgit batch < deals.jsonl > auctions.jsonl

`bid` prints the deal and its auction as the C# `bridgit bid` command does,
without the board dump that C# adds whenever no rule fits a hand.

`batch` reads one JSON object per line, `{"id": ..., "deal": ..., "vulnerable": ...}`
(only `deal` is required), and writes one line for each with the `calls`: seat,
call, annotations and descriptions. A bad line gives `{"id": ..., "error": ...}`,
the other deals are still bid and the exit status is 1.

## Pilot: rules in YAML

`src/bridgit/systems/yaml_pilot/` holds the 1NT opening with natural replies and
Stayman, and some raises of a suit opening with general bidding and Blackwood, as
YAML records. It also has suit overcalls, and responder's bids after one.
`rule_book.py` describes the records, `conditions.py` and `overcall.py` the
notation. It has no transfers or takeout doubles, and passes wherever it
has no rule. [YAML_RULES.md](YAML_RULES.md) has the design, the open
questions and the next steps.

    pip install '.[yaml]'
    python -m bridgit bid --rules yaml --deal "N:KQ4.A53.KQ72.K85 JT9.QT8.AJT.J942 A832.KJ94.64.Q73 765.762.9853.AT6"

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
    .venv/bin/python tools/speed.py data/deals-*.jsonl.gz
    .venv/bin/python tools/rule_coverage.py data/*.jsonl.gz > unverified_rules.txt

Each line of a reference file is one deal: the four evaluated hands and, for
every call, the rules considered with their outcomes, the call's annotations and
descriptions, the four public hand summaries and both pair states.

One rule was corrected on purpose: a new suit by responder after an overcall. C# passes
with a long lower suit. `tools/csharp_rules.py` has the C# version, which the
comparisons above use. `check_cli.py` does not, so it can report such deals.

`check_cli.py` also compares everything `python -m bridgit bid` prints with the
output of the C# command. [unverified_rules.txt](unverified_rules.txt) lists the
rules that no reference deal fires: they are ported, but nothing checks what they
show.
