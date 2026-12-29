"""The opening bids."""

from functools import partial

from bridgit.constraints import (
    BALANCED,
    GOOD_PLUS_SUIT,
    NOT_BALANCED,
    high_card_points,
    longer_or_equal_to,
    longer_than,
    longest_major,
    shape,
)
from bridgit.engine import PositionCalls, partner_bids, shows
from bridgit.model import SUITS, Bid, Strain

from . import major_responses, notrump, one_diamond, strong_club, two_clubs, weak_openings
from .partnership import forcing

CLUBS, DIAMONDS, HEARTS, SPADES = SUITS
NT = Strain.NOTRUMP

LIMITED = high_card_points(11, 16)
LIGHT = high_card_points(10, 10)
WEAK = high_card_points(6, 10)
DONT_OPEN = high_card_points(0, 10)


def position_calls(ps):
    return PositionCalls(ps).add_rules(_opening_bids).add_pass_rule(DONT_OPEN)


def _opening_bids(ps):
    rules = _strong_club() + [
        partner_bids(Bid(1, NT), notrump.responses),
        partner_bids(Bid(1, HEARTS), major_responses.one_heart),
        partner_bids(Bid(1, SPADES), major_responses.one_spade),
        partner_bids(Bid(1, DIAMONDS), one_diamond.responses),
        partner_bids(Bid(2, CLUBS), two_clubs.responses),
        partner_bids(Bid(2, NT), weak_openings.two_notrump),
        *(partner_bids(Bid(2, suit), partial(weak_openings.weak_two, suit))
          for suit in SUITS[1:]),
        *(partner_bids(Bid(3, suit), partial(weak_openings.preempt, suit)) for suit in SUITS),
        # The minimum of 2 is what a balanced hand has anyway: showing 0 would widen it.
        shows(Bid(1, NT), high_card_points(15, 17), BALANCED,
              shape(HEARTS, 2, 4), shape(SPADES, 2, 4)),
    ]
    rules += _one_major(LIMITED)
    rules += [
        # Before 1D, which these hands with five clubs would also fit.
        shows(Bid(2, CLUBS), LIMITED, shape(6, 13), longest_major(4)),
        shows(Bid(2, CLUBS), LIMITED, shape(5), shape(HEARTS, 4), shape(SPADES, 0, 4)),
        shows(Bid(2, CLUBS), LIMITED, shape(5), shape(SPADES, 4), shape(HEARTS, 0, 4)),
    ]
    rules += _one_diamond(LIMITED)
    rules += _weak_openings()
    if ps.seat == 3:
        rules += _light_openings()
    return rules


def _strong_club():
    one_club = Bid(1, CLUBS)
    seventeen = high_card_points(17, 17)
    return [
        forcing(one_club, strong_club.responses),
        shows(one_club, high_card_points(18, 40)),
        shows(one_club, seventeen, NOT_BALANCED),
        # A hand with a five-card major does not count as balanced.
        shows(one_club, seventeen, shape(HEARTS, 5, 13)),
        shows(one_club, seventeen, shape(SPADES, 5, 13)),
    ]


def _one_major(range_):
    return [
        shows(Bid(1, SPADES), range_, shape(5, 13), longer_or_equal_to(HEARTS)),
        shows(Bid(1, HEARTS), range_, shape(5, 13), longer_than(SPADES)),
    ]


def _one_diamond(range_, clubs=5):
    """Whatever is left. It says nothing about diamonds."""
    return [shows(Bid(1, DIAMONDS), range_, longest_major(4), shape(CLUBS, 0, clubs))]


def _weak_openings():
    rules = [shows(Bid(2, NT), WEAK, shape(CLUBS, 5, 13), shape(DIAMONDS, 5, 13))]
    rules += [shows(Bid(3, suit), WEAK, shape(7, 13)) for suit in reversed(SUITS)]
    rules += _weak_twos(6, 13)
    # There is no weak two in clubs.
    rules.append(shows(Bid(3, CLUBS), WEAK, shape(6), GOOD_PLUS_SUIT))
    return rules


def _light_openings():
    """Third seat: a point or a card weaker, but not both."""
    # Five clubs and a four-card major are too light for 2C, and 1D would have no good rebid.
    return _one_major(LIGHT) + _one_diamond(LIGHT, clubs=4) + _weak_twos(5, 5, GOOD_PLUS_SUIT)


def _weak_twos(low, high, *constraints):
    return [
        shows(Bid(2, suit), WEAK, shape(low, high), *constraints)
        for suit in (SPADES, HEARTS, DIAMONDS)
    ]
