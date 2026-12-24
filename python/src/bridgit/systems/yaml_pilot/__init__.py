"""Pilot: the 1NT opening and its answers as YAML files instead of Python.

Needs PyYAML (pip install '.[yaml]'). The normal system does not use it.
"""

from pathlib import Path

from .rule_book import RuleBook

_FOLDER = Path(__file__).parent

SYSTEM = RuleBook.load(_FOLDER / "openings.yaml", _FOLDER / "1NT.yaml")
