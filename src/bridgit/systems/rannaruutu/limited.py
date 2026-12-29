"""Natural bidding after 1C-1D and a rebid that is not forcing, for either partner.

Opener has 17-21 points and responder 0-7, so there is no slam. Game needs 24 points with a
major fit and 25 without.
"""

from bridgit.constraints import NOT_BALANCED, shape
from bridgit.engine import Role, partner_bids, shows
from bridgit.model import PASS, SUITS, Bid, Strain

from .fallback import MAJORS, MINORS, in_game
from .game_force import major_fits
from .partnership import together

NT = Strain.NOTRUMP

MAJOR_GAME = (24, 40)
MAJOR_INVITE = (22, 23)
NOTRUMP_GAME = (25, 40)
NOTRUMP_INVITE = (23, 24)


def limited(ps):
    if in_game(ps):
        return [shows(PASS)]
    rules = [partner_bids(limited), *major_fits(ps, forced=False)]
    trumps = ps.contract.bid.suit
    raised = trumps is not None and ps.pair_state.first_to_show(trumps) is ps
    if raised and trumps.is_major:
        return [*rules, shows(PASS)]
    rules += _long_majors(ps)
    rules.append(shows(Bid(3, NT), together(ps, NOTRUMP_GAME)))
    if raised:
        return [*rules, shows(PASS)]
    if ps.role is Role.OPENER:
        rules += _second_suits(ps)
        if ps.forced_to_bid:
            rules += _long_minors(ps)
    rules.append(shows(Bid(2, NT), together(ps, NOTRUMP_INVITE)))
    if ps.forced_to_bid:
        cheapest = next(
            bid for level in (1, 2, 3) if ps.is_valid_next_call(bid := Bid(level, NT))
        )
        return [*rules, shows(cheapest)]
    return [*rules, *_preference(ps), shows(PASS)]


def _shown(ps, suit):
    return ps.public_summary.suits[suit].get_shape()[0]


def _long_majors(ps):
    """A sixth card that partner does not know of."""
    rules = []
    six = shape(6, 13)
    for major in MAJORS:
        if 4 <= _shown(ps, major) < 6:
            rules += [
                shows(Bid(4, major), together(ps, MAJOR_GAME), six),
                shows(Bid(3, major), together(ps, MAJOR_INVITE), six),
                shows(Bid(2, major), together(ps, (0, 21)), six),
            ]
    return rules


def _second_suits(ps):
    """At the two level, the longest first."""
    suits = [
        suit for suit in reversed(SUITS)
        if not ps.pair_state.have_shown_suit(suit) and not ps.is_valid_next_call(Bid(1, suit))
    ]
    return [
        shows(Bid(2, suit), NOT_BALANCED, shape(low, high))
        for low, high in ((5, 13), (4, 4)) for suit in suits
    ]


def _long_minors(ps):
    """At the three level, for a hand that must bid: a second five-card minor or a sixth card."""
    return [
        shows(Bid(3, minor), NOT_BALANCED, shape(6 if _shown(ps, minor) >= 4 else 5, 13))
        for minor in sorted(MINORS, key=lambda minor: _shown(ps, minor))
        if _shown(ps.partner, minor) < 4 and not ps.is_valid_next_call(Bid(2, minor))
    ]


def _preference(ps):
    """Back to partner's first suit, with two cards and no fit for the second."""
    second = ps.contract.bid.suit
    if second is None:
        return []
    return [
        shows(Bid(2, first), shape(2, 3), shape(second, 0, 3))
        for first in MAJORS
        if first is not second and _shown(ps.partner, first) >= 5
    ]
