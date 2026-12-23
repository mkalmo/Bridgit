"""Jacoby2NT.cs: a game-forcing raise of a major."""

from bridgit.constraints import dummy_points, fit, is_opening_bid, points, shape
from bridgit.engine import PositionCalls, partner_choices, properties, shows
from bridgit.model import PASS, Bid, Strain, Suit

from . import slam, user_text

_RESPOND = (13, 40)
_OPENER_MIN = (12, 13)
_OPENER_MEDIUM = (14, 15)
_OPENER_MAX = (16, 40)

_1H, _1S = Bid(1, Suit.HEARTS), Bid(1, Suit.SPADES)
_2NT = Bid(2, Strain.NOTRUMP)
_3C, _3D, _3H, _3S = (Bid(3, suit) for suit in Suit)
_3NT = Bid(3, Strain.NOTRUMP)
_4H, _4S = Bid(4, Suit.HEARTS), Bid(4, Suit.SPADES)


def initiate(ps):
    suit = ps.partner.bid.suit
    if suit not in (Suit.HEARTS, Suit.SPADES):
        return []
    return [
        properties(_2NT, _opener_rebid, forcing_to_game=True, trump=suit,
                   alert=user_text.JACOBY_2NT_DESCRIPTION, convention=user_text.JACOBY_2NT),
        shows(_2NT, fit(suit), shape(suit, 4, 10), dummy_points(suit, _RESPOND)),
    ]


def _opener_rebid(ps):
    hearts, spades = is_opening_bid(_1H), is_opening_bid(_1S)
    short = user_text.SHOWS_VOID_OR_SINGLETON
    return PositionCalls(ps).add_rules([
        partner_choices(_place_contract),
        properties(_3C, alert=short),
        properties(_3D, alert=short),
        properties(_3H, alert=short, only_if=spades),
        properties(_3S, alert=short, only_if=hearts),
        shows(_3C, shape(0, 1)),
        shows(_3D, shape(0, 1)),
        shows(_3H, spades, shape(0, 1)),
        shows(_3S, hearts, shape(0, 1)),
        shows(_3H, hearts, points(_OPENER_MAX)),
        shows(_3S, spades, points(_OPENER_MAX)),
        shows(_3NT, points(_OPENER_MEDIUM)),
        shows(_4H, hearts, points(_OPENER_MIN)),
        shows(_4S, spades, points(_OPENER_MIN)),
    ])


def _place_contract(ps):
    choices = PositionCalls(ps)
    choices.add_rules(slam.initiate_blackwood)
    choices.add_rules([
        shows(_4H, is_opening_bid(_1H)),
        shows(_4S, is_opening_bid(_1S)),
        shows(PASS),
    ])
    return choices
