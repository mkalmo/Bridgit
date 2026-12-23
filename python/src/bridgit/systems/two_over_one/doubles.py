"""TakeoutDouble.cs."""

from bridgit.constraints import is_bid_available, points, shape
from bridgit.engine import properties, shows
from bridgit.model import DOUBLE, SUITS, Strain, Suit

from . import user_text
from .pending import not_ported

_TAKEOUT_RANGE = (12, 16)
_STRONG_TAKEOUT = (17, 100)


def initiate_takeout(ps):
    if not ps.is_opponents_contract or ps.opening_bid.strain == Strain.NOTRUMP:
        return []
    if ps.contract.bid.level > 3:
        return []
    shapes = [
        shape(s, 0, 4) if ps.opps_pair_state.have_shown_suit(s) else shape(s, 3, 4)
        for s in SUITS
    ]
    return [
        properties(DOUBLE, not_ported("TakeoutDouble.Respond"),
                   convention=user_text.TAKEOUT_DOUBLE, forcing_1_round=True),
        shows(DOUBLE, points(_STRONG_TAKEOUT)),
        shows(DOUBLE, points(_TAKEOUT_RANGE), is_bid_available(4, Suit.CLUBS), *shapes),
    ]
