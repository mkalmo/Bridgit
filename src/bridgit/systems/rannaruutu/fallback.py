"""Simple natural bidding, for everything that has no rules of its own yet.

It counts high card points only. What partner has shown is read when the rules are made, so
that a call keeps its meaning when partner shows more later.
"""

from bridgit.constraints import (
    BALANCED,
    IS_NEW_SUIT,
    IS_NON_JUMP,
    OPPS_STOPPED,
    high_card_points,
    shape,
)
from bridgit.engine import Role, shows
from bridgit.model import PASS, SUITS, Bid, Strain, Suit

NT = Strain.NOTRUMP
MINORS = (Suit.CLUBS, Suit.DIAMONDS)
MAJORS = (Suit.SPADES, Suit.HEARTS)

# High card points of the two hands together.
ONE_NOTRUMP = (17, 22)
RAISE_TO_2 = (17, 20)
RAISE_TO_3 = (21, 24)
TWO_NOTRUMP = (23, 24)
GAME = (25, 32)
MINOR_GAME = (28, 32)
SLAM = (33, 40)


def natural_bids(ps):
    rules = _slams(ps)
    if not _in_game(ps):
        rules += _games_and_raises(ps)
        rules += _new_suits_and_notrump(ps)
        rules += _forced_bids(ps)
    rules.append(shows(PASS))
    return rules


def _together(ps, range_, own=0):
    """The points this hand needs for the pair to have at least `range_`, and `own` or more."""
    partners = (ps.partner.public_summary.high_card_points or (0, 40))[0]
    low, high = range_
    return high_card_points(max(low - partners, own), high - partners)


def _fit(ps, suit):
    """The cards this hand needs for an eight-card fit."""
    return shape(suit, max(8 - ps.partner.public_summary.suits[suit].get_shape()[0], 0), 13)


def _in_game(ps):
    bid = ps.contract.bid
    if bid is None or ps.is_opponents_contract:
        return False
    if bid.suit is None:
        return bid.level >= 3
    return bid.level >= (4 if bid.suit.is_major else 5)


def _raised_suit(ps):
    """This hand's suit, if partner's last call raised it."""
    bid = ps.partner.bid
    if bid is None or bid.suit is None:
        return None
    return bid.suit if ps.pair_state.first_to_show(bid.suit) is ps else None


def _slams(ps):
    points = _together(ps, SLAM)
    rules = [shows(Bid(6, s), points, _fit(ps, s)) for s in MAJORS]
    rules.append(shows(Bid(6, NT), points, OPPS_STOPPED))
    return rules


def _games_and_raises(ps):
    raised = _raised_suit(ps)
    majors = [s for s in MAJORS if raised in (None, s)]
    minors = [s for s in MINORS if raised in (None, s)]

    def raises(level, suits, range_):
        return [shows(Bid(level, s), _together(ps, range_), _fit(ps, s)) for s in suits]

    return [
        *raises(4, majors, GAME),
        shows(Bid(3, NT), _together(ps, GAME), OPPS_STOPPED),
        *raises(5, minors, MINOR_GAME),
        *raises(3, majors, RAISE_TO_3),
        shows(Bid(2, NT), _together(ps, TWO_NOTRUMP), OPPS_STOPPED),
        *raises(3, minors, RAISE_TO_3),
        *raises(2, majors + minors, RAISE_TO_2),
    ]


def _new_suits_and_notrump(ps):
    """Up to the two level, while the pair is still looking for a strain."""
    one_notrump = Bid(1, NT)
    if ps.role is Role.OVERCALLER:
        if ps.bid is not None or ps.partner.bid is not None:
            return []
        return [
            shows(one_notrump, high_card_points(16, 18), BALANCED, OPPS_STOPPED),
            *_new_suits(1, 5, 8),
            *_new_suits(2, 5, 11),
        ]
    if ps.partner.bid is None or _raised_suit(ps) is not None:
        return []
    own_suits = [
        shows(Bid(2, s), IS_NON_JUMP, shape(6, 13))
        for s in SUITS
        if ps.pair_state.first_to_show(s) is ps
    ]
    if ps.partner.bid.suit is None:
        return own_suits
    if ps.role is Role.OPENER:
        return [
            *_new_suits(1, 4, 0),
            shows(one_notrump, _together(ps, ONE_NOTRUMP), BALANCED, OPPS_STOPPED),
            *own_suits,
            *_new_suits(2, 4, 0),
        ]
    return [
        *_new_suits(1, 4 if ps.role is Role.RESPONDER else 5, 6),
        *own_suits,
        *_new_suits(2, 5, 10),
        shows(one_notrump, _together(ps, ONE_NOTRUMP, own=6), OPPS_STOPPED),
    ]


def _new_suits(level, shortest, points):
    """The longest suit first. Of two long suits the higher, of two four-card suits the lower."""
    rules = []
    for length in range(13, shortest - 1, -1):
        for suit in SUITS if length == 4 else reversed(SUITS):
            constraints = [IS_NEW_SUIT, IS_NON_JUMP, shape(length)]
            if points:
                constraints.append(high_card_points(points, 40))
            rules.append(shows(Bid(level, suit), *constraints))
    return rules


def _forced_bids(ps):
    """Partner's bid was forcing and the next opponent did not bid."""
    if not ps.forced_to_bid or not (ps.rho.passed or ps.rho.doubled):
        return []
    return [
        *_new_suits(1, 4, 0),
        *_new_suits(2, 5, 0),
        *(shows(Bid(level, NT), IS_NON_JUMP) for level in (1, 2, 3)),
    ]
