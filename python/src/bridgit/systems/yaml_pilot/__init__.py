"""Pilot: parts of the system as YAML files instead of Python. YAML_RULES.md says which.

Needs PyYAML (pip install '.[yaml]'). The normal system does not use it.
"""

from pathlib import Path

from .rule_book import RuleBook

_FOLDER = Path(__file__).parent

_FILES = ("openings", "1NT", "minors", "majors", "overcalls", "general", "slam")

SYSTEM = RuleBook.load(*(_FOLDER / f"{name}.yaml" for name in _FILES))
