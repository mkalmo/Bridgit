"""Pilot: the 1NT opening and Blackwood after 1H-3H and 1S-3S as YAML files
instead of Python.

Needs PyYAML (pip install '.[yaml]'). The normal system does not use it.
"""

from pathlib import Path

from .rule_book import RuleBook

_FOLDER = Path(__file__).parent

SYSTEM = RuleBook.load(
    *(_FOLDER / name for name in ("openings.yaml", "1NT.yaml", "majors.yaml", "slam.yaml"))
)
