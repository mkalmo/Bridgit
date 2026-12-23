"""Compete.cs and ForcedBid.cs: the calls left when nothing more specific applies."""

from bridgit.constraints import (
    FIT_8_PLUS,
    IS_FORCED_TO_GAME,
    IS_NON_JUMP,
    IS_OPPS_CONTRACT,
    OPPS_STOPPED,
    fit,
    not_,
    pair_points,
)
from bridgit.engine import shows
from bridgit.model import PASS, Bid, Strain, Suit

from . import slam

NT = Strain.NOTRUMP

COMPETE_TO_2 = pair_points(20, 22)
COMPETE_TO_3 = pair_points(23, 25)
COMPETE_TO_2NT = pair_points(20, 24)
COMPETE_TO_3NT = pair_points(25, 31)
COMPETE_TO_4 = pair_points(26, 28)
COMPETE_TO_5 = pair_points(29, 32)

_MINORS = (Suit.CLUBS, Suit.DIAMONDS)
_MAJORS = (Suit.HEARTS, Suit.SPADES)


def comp_bids(ps):
    rules = slam.initiate_blackwood(ps) + slam.initiate_gerber(ps)
    rules += [shows(Bid(4, s), FIT_8_PLUS, COMPETE_TO_4) for s in _MAJORS]
    rules += [shows(Bid(4, s), IS_FORCED_TO_GAME, FIT_8_PLUS, COMPETE_TO_3) for s in _MAJORS]
    rules += [shows(Bid(4, s), FIT_8_PLUS, COMPETE_TO_5) for s in _MAJORS]
    rules += [shows(Bid(2, s), FIT_8_PLUS, COMPETE_TO_2) for s in Suit]
    rules += [shows(Bid(3, s), FIT_8_PLUS, COMPETE_TO_3) for s in Suit]
    rules += [
        shows(Bid(3, NT), OPPS_STOPPED, COMPETE_TO_3NT),
        shows(Bid(2, NT), IS_OPPS_CONTRACT, OPPS_STOPPED, COMPETE_TO_2NT),
        shows(Bid(4, Suit.CLUBS), not_(slam.GERBER_APPLIES), FIT_8_PLUS, COMPETE_TO_4),
        shows(Bid(4, Suit.DIAMONDS), FIT_8_PLUS, COMPETE_TO_4),
    ]
    rules += [shows(Bid(5, s), FIT_8_PLUS, COMPETE_TO_5) for s in _MINORS]
    rules += forced_bids(ps)
    rules.append(shows(PASS))
    return rules


def forced_bids(ps):
    if not ps.forced_to_bid:
        return []
    rules = [shows(Bid(2, s), fit()) for s in Suit]
    rules += [shows(Bid(level, s), IS_NON_JUMP, fit()) for level in (3, 4) for s in Suit]
    # The worst cases: no-trump without a 7-card fit.
    rules += [
        shows(Bid(1, NT)),
        shows(Bid(2, NT), IS_NON_JUMP),
        shows(Bid(3, NT), IS_NON_JUMP),
    ]
    return rules
