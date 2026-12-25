"""Lists the rules that no deal of the reference files ever fires, so that
nothing compares what they show with C#.

    python tools/rule_coverage.py data/*.jsonl.gz > unverified_rules.txt

A rule is a call of shows() in the bidding system. It fires when the hand of the
seat fits it. The YAML tables are not included; test_notrump_tables.py checks those.
"""

import ast
import sys
from pathlib import Path

import reference_data
import bridgit.systems
from bridgit.engine import rules
from bridgit.engine.choices import Outcome, PositionCalls

SYSTEM = Path(bridgit.systems.__file__).parent / "two_over_one"


def rule_sites():
    """(file, first line, last line) of every shows() in the system."""
    for path in sorted(SYSTEM.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text("utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "shows":
                yield str(path), node.lineno, node.end_lineno


def record_origins():
    """Makes every BidRule remember the line of the system that created it."""
    create = rules.BidRule.__init__

    def created(self, call, constraints=()):
        create(self, call, constraints)
        frame = sys._getframe(1)
        while frame and Path(frame.f_code.co_filename).parent != SYSTEM:
            frame = frame.f_back
        self.origin = frame and (frame.f_code.co_filename, frame.f_lineno)

    rules.BidRule.__init__ = created


# Before the system is loaded, because its tables are built then.
record_origins()
from trace_python import trace  # noqa: E402


def fired_lines(records):
    """The origins of the rules that fit a hand somewhere in the records."""
    fired = set()
    original = PositionCalls.log_rule

    def log_rule(self, rule):
        original(self, rule)
        if self.log[-1][1] is Outcome.CHOSEN and rule.origin:
            fired.add(rule.origin)

    PositionCalls.log_rule = log_rule
    for record in records:
        trace(record, len(record.get("steps", [])))
    PositionCalls.log_rule = original
    return fired


def main():
    fired = fired_lines(r for path in sys.argv[1:] for r in reference_data.read(path))
    sites = sorted(set(rule_sites()))
    unfired = [
        (file, first, last) for file, first, last in sites
        if not any(f == file and first <= line <= last for f, line in fired)
    ]
    print(f"# {len(unfired)} of {len(sites)} rules never fire in {len(sys.argv) - 1} reference files.")
    for file, first, _ in unfired:
        source = Path(file).read_text("utf-8").splitlines()[first - 1].strip()
        print(f"{Path(file).name}:{first}: {source}")


if __name__ == "__main__":
    main()
