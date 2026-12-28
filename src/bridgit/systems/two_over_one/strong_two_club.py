"""Strong.cs, the 2C opening and what follows it."""

from bridgit.constraints import (
    BALANCED,
    FIT_8_PLUS,
    GOOD_PLUS_SUIT,
    IS_NON_JUMP,
    IS_REBID,
    is_last_bid,
    partner,
    points,
    shape,
)
from bridgit.engine import PositionCalls, partner_bids, partner_choices, properties, shows
from bridgit.model import PASS, Bid, Strain, Suit

from . import notrump, slam, user_text

CLUBS, DIAMONDS, HEARTS, SPADES = Suit

_2C, _2D, _2H, _2S, _2NT = (Bid(2, strain) for strain in Strain)
_3C, _3D, _3H, _3S, _3NT = (Bid(3, strain) for strain in Strain)
_4C, _4D, _4H, _4S = (Bid(4, suit) for suit in Suit)
_5C, _5D = Bid(5, CLUBS), Bid(5, DIAMONDS)

STRONG_OPEN_RANGE = (22, 40)
_GAME_IN_HAND = (25, 40)
_POSITIVE_RESPONSE = (8, 18)
_WAITING = (0, 18)
_BUST = (0, 4)
_SUIT_NOT_BUST = (5, 7)
_NOTRUMP_NOT_BUST = (5, 9)


def open_2c(ps):
    return [
        properties(_2C, _respond, forcing_1_round=True, convention=user_text.STRONG),
        shows(_2C, points(STRONG_OPEN_RANGE)),
    ]


def _respond(ps):
    choices = PositionCalls(ps)
    if not ps.rho.passed:
        # TODO: Nothing over interference yet.
        choices.add_pass_rule()
        return choices
    positive = points(_POSITIVE_RESPONSE)
    suit = (positive, shape(5, 11), GOOD_PLUS_SUIT)
    choices.add_rules([
        properties([_2H, _2S, _2NT, _3C, _3D], _opener_rebid_positive, forcing_to_game=True),
        shows(_2H, *suit),
        shows(_2S, *suit),
        shows(_2NT, positive, BALANCED),
        shows(_3C, *suit),
        shows(_3D, *suit),
        properties(_2D, _opener_rebid_waiting, forcing_1_round=True),
        shows(_2D, points(_WAITING)),
    ])
    return choices


def _opener_rebid_waiting(ps):
    choices = PositionCalls(ps)
    choices.add_rules(notrump.two_notrump(notrump.TWO_NT_AFTER_2C))
    choices.add_rules(notrump.three_notrump(notrump.THREE_NT_AFTER_2C))
    suits = [_2H, _2S, _3C, _3D]
    choices.add_rules([
        properties(suits, _responder_second_bid, forcing_1_round=True),
        *[shows(bid, shape(5, 11)) for bid in suits],
    ])
    return choices


def _opener_rebid_positive(ps):
    choices = PositionCalls(ps)
    choices.add_rules(slam.initiate_blackwood)
    choices.add_rules(slam.initiate_gerber)
    choices.add_rules([
        partner_choices(_responder_second_bid),
        # Supporting responder's suit comes first.
        *[shows(bid, FIT_8_PLUS) for bid in (_3H, _3S, _4C, _4D)],
        *[shows(bid, shape(5, 11)) for bid in (_2S, _3C, _3D, _3H)],
        shows(_3S, IS_NON_JUMP, shape(5, 11)),
        shows(_3NT, BALANCED),
        shows(_4C, shape(5, 11), IS_NON_JUMP),
    ])
    return choices


def _responder_second_bid(ps):
    bust, not_bust = points(_BUST), points(_SUIT_NOT_BUST)
    after_3c = partner(is_last_bid(_3C))
    choices = PositionCalls(ps)
    choices.add_rules(slam.initiate_blackwood)
    choices.add_rules(slam.initiate_gerber)
    choices.add_rules([
        partner_bids(_opener_place_contract),
        *[shows(bid, FIT_8_PLUS) for bid in (_3H, _3S, _4C, _4D)],
        # A bust hand bids the cheapest minor.
        properties(_3C, _partner_is_bust, forcing_1_round=True),
        properties(_3D, _partner_is_bust, forcing_1_round=True, only_if=after_3c),
        shows(_3C, bust),
        shows(_3D, after_3c, bust),
        # A 5-card major.
        shows(_2S, shape(5, 11), not_bust),
        shows(_3H, shape(5, 11), not_bust),
        shows(_3S, IS_NON_JUMP, shape(5, 11), not_bust),
        shows(_3NT, points(_NOTRUMP_NOT_BUST)),
    ])
    choices.add_pass_rule()
    return choices


def _opener_place_contract(ps):
    return [
        *slam.initiate_blackwood(ps),
        *[shows(bid, FIT_8_PLUS) for bid in (_4H, _4S, _4C, _4D)],
        shows(_3NT),
        shows(PASS),  # Already in game.
    ]


def _partner_is_bust(ps):
    game = points(_GAME_IN_HAND)
    return PositionCalls(ps).add_rules([
        shows(_4H, IS_REBID, game),
        shows(_4S, IS_REBID, game),
        shows(_5C, IS_REBID, shape(7, 11), game),
        shows(_5D, IS_REBID, shape(7, 11), game),
        shows(_3NT, game),
        # Partner is bust, so back to the first suit.
        *[shows(bid, IS_REBID) for bid in (_3H, _3S, _4C, _4D)],
    ])
