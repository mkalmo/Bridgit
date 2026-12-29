"""The first call of the side that did not open.

The same bid can mean different things by the auction. Its answers are then set up for the one
meaning it has, because the last answers given for a call replace the others.

An opening is artificial if it does not show its suit, as this system's own 1C and 1D.
"""

from functools import partial

from bridgit.constraints import (
    BALANCED,
    DECENT_PLUS_SUIT,
    GOOD_PLUS_SUIT,
    IS_NON_JUMP,
    IS_SINGLE_JUMP,
    OPPS_STOPPED,
    high_card_points,
    is_jump,
    longest_major,
    shape,
)
from bridgit.engine import partner_bids, shows
from bridgit.model import DOUBLE, PASS, SUITS, Bid, Strain

from . import advances, notrump, weak_openings
from .fallback import MINORS
from .partnership import forcing, to_play

CLUBS, DIAMONDS, HEARTS, SPADES = SUITS
NT = Strain.NOTRUMP

OVERCALL = high_card_points(8, 15)
CONSTRUCTIVE = high_card_points(11, 15)
WEAK = high_card_points(6, 10)
STRONG = high_card_points(16, 40)
BOTH_MINORS = (shape(CLUBS, 5, 13), shape(DIAMONDS, 5, 13))


def first_bid(ps):
    bid, opening = ps.contract.bid, ps.opening_bid
    theirs = ps.opps_pair_state.shown_suits
    if bid == Bid(1, NT) and opening == bid:
        special = _both_majors() + _double_1nt()
    elif opening == bid == Bid(1, CLUBS) and not theirs:
        special = _both_majors() + _double_1c()
    else:
        special = []
    rules = list(special)
    # With 16 or more points a hand starts with a double, or with one no-trump.
    rules += _two_suiters(bid, opening, theirs)
    rules += _one_level(theirs)
    rules += _notrump(ps, bid, theirs)
    if not special:
        rules += _takeout(ps, bid, opening, theirs)
    rules += _weak_jumps(theirs, opening)
    rules += _higher_overcalls(ps, bid, opening, theirs, both_majors=bool(special))
    return [*rules, shows(PASS)]


def _unshown(theirs):
    """The suits an overcall can be made in, the highest first."""
    return [suit for suit in reversed(SUITS) if suit not in theirs]


# Overcalls.


def _one_level(theirs):
    rules = []
    for n in range(13, 4, -1):
        for suit in _unshown(theirs):
            bid = Bid(1, suit)
            rules += [
                partner_bids(bid, partial(advances.after_overcall, suit)),
                # With six cards, 6-10 points are a weak jump instead.
                shows(bid, OVERCALL if n == 5 else CONSTRUCTIVE, shape(n)),
            ]
    return rules


def _weak_jumps(theirs, opening):
    """As weak as our own openings at the same level, and answered in the same way."""
    if opening.level > 1:
        return []
    rules = []
    for suit in _unshown(theirs):
        two, three = Bid(2, suit), Bid(3, suit)
        rules += [
            shows(three, is_jump(1, 2), WEAK, shape(7, 13)),
            partner_bids(three, partial(weak_openings.preempt, suit)),
        ]
        if suit is not CLUBS:
            rules += [
                shows(two, IS_SINGLE_JUMP, WEAK, shape(6, 13)),
                partner_bids(two, partial(weak_openings.weak_two, suit)),
            ]
    return rules


def _higher_overcalls(ps, bid, opening, theirs, both_majors):
    """Without a jump. Over a weak opening they are constructive. At the two level a hand with
    8-10 points needs six cards. Five cards are a decent suit there, and a good one at the
    three level."""
    rules = []
    after = advances.after_overcall
    weak_opening = opening.level > 1
    for n in range(13, 4, -1):
        for suit in _unshown(theirs):
            two, three, four = (Bid(level, suit) for level in (2, 3, 4))
            if ps.contract.is_jump(two) == 0 and not (both_majors and suit is CLUBS):
                enough = OVERCALL if n >= 6 and not weak_opening else CONSTRUCTIVE
                decent = [] if n >= 6 else [DECENT_PLUS_SUIT]
                rules += [
                    partner_bids(two, partial(after, suit)),
                    shows(two, enough, shape(n), *decent),
                ]
            if ps.contract.is_jump(three) == 0:
                good = [] if n >= 6 else [GOOD_PLUS_SUIT]
                rules += [
                    partner_bids(three, partial(after, suit)),
                    shows(three, high_card_points(12, 15), shape(n), *good),
                ]
            if suit.is_major and n >= 6 and bid.level >= 3:
                rules += [
                    *to_play(four), shows(four, IS_NON_JUMP, high_card_points(13, 40), shape(n)),
                ]
    return rules


# No-trump.


def _notrump(ps, bid, theirs):
    """No five-card major, as in the opening."""
    if not theirs:
        return []
    one, two, three = (Bid(level, NT) for level in (1, 2, 3))
    hand = (BALANCED, OPPS_STOPPED, longest_major(4))
    if bid.level == 1:
        if ps.contract.pass_ends_auction:
            return [
                partner_bids(one, advances.after_balancing_1nt),
                shows(one, high_card_points(12, 15), *hand),
            ]
        return [
            partner_bids(one, notrump.responses), shows(one, high_card_points(16, 18), *hand),
        ]
    return [
        partner_bids(two, advances.after_2nt),
        partner_bids(three, advances.after_3nt),
        shows(two, IS_NON_JUMP, high_card_points(16, 18), *hand),
        shows(three, IS_NON_JUMP, high_card_points(16, 21), OPPS_STOPPED, longest_major(4)),
    ]


# Two suits.


def _two_suiters(bid, opening, theirs):
    rules = []
    if bid == opening and bid.level == 1 and bid.suit in theirs and bid.suit.is_major:
        michaels = Bid(2, bid.suit)
        other = SPADES if bid.suit is HEARTS else HEARTS
        rules.append(forcing(michaels, partial(advances.after_michaels, bid.suit, other),
                             convention="Michaels"))
        rules += [
            shows(michaels, high_card_points(8, 40), shape(other, 5, 13), shape(minor, 5, 13))
            for minor in MINORS
        ]
    if not any(minor in theirs for minor in MINORS) and bid == opening:
        two, four = Bid(2, NT), Bid(4, NT)
        if bid.level == 1:
            rules += [
                partner_bids(two, weak_openings.two_notrump),
                shows(two, WEAK, *BOTH_MINORS),
            ]
        elif bid.suit is not None and bid.level <= 3:
            rules += [
                forcing(four, advances.after_4nt),
                shows(four, high_card_points(8, 15), *BOTH_MINORS),
            ]
    return rules


def _both_majors():
    """2C over 1NT and over an artificial 1C: at least 5-4."""
    bid = Bid(2, CLUBS)
    return [
        forcing(bid, advances.after_both_majors, convention="Both majors"),
        shows(bid, OVERCALL, shape(HEARTS, 5, 13), shape(SPADES, 4, 13)),
        shows(bid, OVERCALL, shape(SPADES, 5, 13), shape(HEARTS, 4, 13)),
    ]


# Doubles.


def _double_1nt():
    return [partner_bids(DOUBLE, advances.after_penalty_double), shows(DOUBLE, STRONG)]


def _double_1c():
    """It shows clubs."""
    return [
        partner_bids(DOUBLE, advances.after_double_of_1c),
        shows(DOUBLE, OVERCALL, shape(CLUBS, 5, 13), *(shape(s, 0, 4) for s in SUITS[1:])),
        shows(DOUBLE, OVERCALL, shape(CLUBS, 6, 13)),
    ]


def _takeout(ps, bid, opening, theirs):
    if opening == bid == Bid(1, DIAMONDS) and not theirs:
        # An artificial 1D: just an opening hand without a five-card major.
        return [
            forcing(DOUBLE, advances.after_double),
            shows(DOUBLE, STRONG),
            shows(DOUBLE, high_card_points(12, 15), longest_major(4), shape(DIAMONDS, 0, 4),
                  shape(CLUBS, 0, 5)),
        ]
    unbid = _unshown(theirs)
    # One no-trump by responder is doubled for takeout of opener's suit.
    suit = theirs[-1] if theirs and bid == Bid(1, NT) else bid.suit
    if opening == Bid(1, NT) or suit not in theirs or len(unbid) < 2 or bid.level > 4:
        return []
    if bid.level == 4:
        return [
            partner_bids(DOUBLE, advances.after_high_double),
            shows(DOUBLE, high_card_points(14, 40), shape(bid.suit, 0, 2)),
        ]
    support = [shape(suit, 3 if len(unbid) == 3 else 4, 13) for suit in unbid]
    balancing = ps.contract.pass_ends_auction
    return [
        forcing(DOUBLE, advances.after_double, convention="Takeout"),
        shows(DOUBLE, STRONG),
        # A five-card major is bid instead, if that is possible at the same level.
        shows(DOUBLE, high_card_points(12, 15), *support, longest_major(4)),
        shows(DOUBLE, high_card_points(10, 11), *support, longest_major(4),
              shape(suit, 0, 2 if balancing else 1)),
    ]
