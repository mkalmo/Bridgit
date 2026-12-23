"""SolidSuit.cs."""

from bridgit.constraints import aces, shape
from bridgit.engine import shows
from bridgit.model import SUITS, Bid


def bids(ps):
    rules = []
    for suit in SUITS:
        rules += [
            shows(Bid(7, suit), shape(13)),
            shows(Bid(7, suit), shape(12), aces(2)),
            shows(Bid(6, suit), shape(12), aces(1)),
        ]
    return rules
