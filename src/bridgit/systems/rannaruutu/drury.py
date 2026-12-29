"""Drury: 2C asks about the quality of partner's third-seat opening or overcall of a major."""

from functools import partial

from bridgit.constraints import high_card_points, shape
from bridgit.engine import partner_bids, shows
from bridgit.model import PASS, SUITS, Bid

from .fallback import slams
from .partnership import accepts, forcing, to_play

CLUBS, DIAMONDS, HEARTS, SPADES = SUITS
ASK = Bid(2, CLUBS)


def ask(major, strength, good):
    """Three cards in the major. Partner has at least opening strength with `good` points."""
    return [
        forcing(ASK, partial(_answers, major, good), convention="Drury"),
        shows(ASK, strength, shape(major, 3, 13)),
    ]


def _answers(major, good, ps):
    minimum, strong = high_card_points(0, good - 1), high_card_points(good, 40)
    two, three, diamonds = Bid(2, major), Bid(3, major), Bid(2, DIAMONDS)
    others = [Bid(2 if major < suit else 3, suit) for suit in SUITS if suit is not major]
    if major is SPADES:
        others[-1] = Bid(2, HEARTS)
    rules = [
        partner_bids(two, partial(_after_minimum, major, 13)),
        forcing(diamonds, partial(_after_minimum, major, 14)),
        *(forcing(bid, partial(_after_strong, major), to_game=True) for bid in (*others, three)),
    ]
    rules += [shows(bid, strong, shape(4, 13)) for bid in others]
    return [
        *rules,
        shows(three, strong),
        shows(two, minimum, shape(6, 13)),
        shows(diamonds, minimum),
    ]


def _after_minimum(major, game, ps):
    """`game` points are enough opposite a minimum. Up to two less invite."""
    two, three, four = (Bid(level, major) for level in (2, 3, 4))
    return [
        *slams(ps),
        *to_play(two, four),
        partner_bids(three, accepts(four, 10)),
        shows(four, high_card_points(game, 40)),
        shows(three, high_card_points(12, game - 1)),
        shows(two),
        shows(PASS),
    ]


def _after_strong(major, ps):
    return [*slams(ps), *to_play(Bid(4, major)), shows(Bid(4, major))]
