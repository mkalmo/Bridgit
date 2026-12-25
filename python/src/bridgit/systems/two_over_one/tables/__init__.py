"""The parts of the system that are YAML tables, and the Python rules they use.

YAML_RULES.md describes the format.
"""

from pathlib import Path

from bridgit.model import Bid, Suit
from bridgit.systems.yaml_rules import RuleBook

from .. import rebids, slam, solid_suit, transfers

_FOLDER = Path(__file__).parent

# "Include: python gerber" or "Answers: python gerber answers" in a table. The words are
# the names of its point ranges.
PYTHON = {
    "gerber": lambda words: slam.initiate_gerber,
    "gerber answers": lambda words: slam.respond_aces,
    "solid suits": lambda words: solid_suit.bids,
    "answers to a new suit": lambda words: rebids.responder_changed_suits,
    "answers to a major raise": lambda words: rebids.responder_raised_major,
    "answers to a minor raise": lambda words: rebids.responder_raised_minor,
    "opener after a pass": lambda words: rebids.responder_passed_in_competition,
    "transfers": transfers.initiate,
    "transfers over 2NT": transfers.initiate_over_2nt,
}


RESPONDER_OVERCALLED = _FOLDER / "responder_overcalled.yaml"

# The tables for after an overcall that Python uses, and the bids of partner.
_OVERCALLED = {"responder overcalled": [Bid(1, suit) for suit in Suit]}


def load(change=None):
    """The tables. change(records) can return other records, for comparisons."""
    paths = (_FOLDER / "1NT.yaml", _FOLDER / "2NT.yaml", RESPONDER_OVERCALLED)
    return RuleBook.load(*paths, python=PYTHON, overcalled=_OVERCALLED, change=change)


TABLES = load()
