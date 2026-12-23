"""Strong.cs, the 2C opening."""

from bridgit.constraints import points
from bridgit.engine import properties, shows
from bridgit.model import Bid, Strain

from . import user_text
from .pending import not_ported

STRONG_OPEN_RANGE = (22, 40)


def open_2c(ps):
    two_c = Bid(2, Strain.CLUBS)
    return [
        properties(two_c, not_ported("Strong2Clubs.Respond"), forcing_1_round=True,
                   convention=user_text.STRONG),
        shows(two_c, points(STRONG_OPEN_RANGE)),
    ]
