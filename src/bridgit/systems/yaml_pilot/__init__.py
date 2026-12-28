"""Pilot: tables that are not yet part of the normal system. YAML_RULES.md says which.

The tables that the normal system uses are in two_over_one/tables.
"""

from pathlib import Path

from bridgit.systems.two_over_one import notrump, tables
from bridgit.systems.yaml_rules import RuleBook

_FOLDER = Path(__file__).parent

_FILES = ("openings", "minors", "majors", "overcalls", "general", "slam")

_PYTHON = tables.PYTHON | {
    "1NT replies": lambda words: notrump.respond_to_one_notrump(notrump.OPENING),
}

SYSTEM = RuleBook.load(
    *(_FOLDER / f"{name}.yaml" for name in _FILES), tables.RESPONDER_OVERCALLED, python=_PYTHON
)
