# Bridgit in Python

A port of the C# `BridgeBidder` library. It makes the same calls with the same
notes; see [PLAN.md](PLAN.md). Python 3.12 or later, and PyYAML.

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

## Rules in YAML

The answers to 1NT and 2NT, and responder's first bid after an overcall, are YAML tables, in
`src/bridgit/systems/two_over_one/tables/`; the other rules are Python. More tables wait in `systems/yaml_pilot/`, which can be tried
with `bid --rules yaml` but passes wherever it has no rule.
[YAML_RULES.md](YAML_RULES.md) has the format, the design and the next steps.

## Development

    python3 -m venv .venv
    .venv/bin/pip install -e '.[dev]'
    .venv/bin/pytest

`tools/game_rate.py` bids random deals with a given strength and counts how many reach game:

    .venv/bin/python tools/game_rate.py --points 25-28            # no major fit, high cards
    .venv/bin/python tools/game_rate.py --points 23-24 --major-fit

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

Two rules were corrected on purpose: a new suit by responder after an overcall, where
C# passes with a long lower suit, and 4C, Gerber, after 1NT-2C-2D, where C# passes with
17+ points. A 2/1 response is also really forcing to game, with natural second bids as in
Larry Cohen's [Two-Over-One GF](https://www.larryco.com/bridge-articles/two-over-one-gf-part-11-responders-rebid);
C# passes there. The later bids after 1H or 1S and a semi-forcing 1NT follow
[this handout](https://www.bridgewebs.com/villages/1NT%20Semi-Forcing.pdf), and opener accepts 2NT
over a minor with 14 points. After a suit at the one level, responder's second bid follows the
[SAYC booklet](https://www.bridgewebs.com/withbill/SAYC%20Annotated.pdf) with this system's ranges:
6-10 points sign off, 11-12 invite, 13+ bid game. The parity test skips all these auctions and `tools/compare.py` reports them.
For the first two `tools/csharp_rules.py` has the C# version, which the comparisons above use. `check_cli.py` does not, so it can report such deals.

`check_cli.py` also compares everything `python -m bridgit bid` prints with the
output of the C# command. [unverified_rules.txt](unverified_rules.txt) lists the
rules that no reference deal fires: they are ported, but nothing checks what they
show.
