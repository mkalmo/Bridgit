"""The parts of the system that are YAML tables, and the Python rules they use.

YAML_RULES.md describes the format.
"""

from pathlib import Path

from bridgit.systems.yaml_rules import RuleBook

from .. import slam, transfers

_FOLDER = Path(__file__).parent

# "Include: python gerber" or "Answers: python gerber answers" in a table. The words are the names of its point ranges.
_PYTHON = {
    "gerber": lambda words: slam.initiate_gerber,
    "gerber answers": lambda words: slam.respond_aces,
    "transfers": transfers.initiate,
    "transfers over 2NT": transfers.initiate_over_2nt,
}


def load(leave_out=()):
    """The tables, without the records with these Ids."""
    paths = (_FOLDER / f"{name}.yaml" for name in ("1NT", "2NT"))
    return RuleBook.load(*paths, python=_PYTHON, leave_out=leave_out)


TABLES = load()
