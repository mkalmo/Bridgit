"""Advance.cs, the calls of the overcaller's partner."""

from bridgit.constraints import (
    GOOD_PLUS_SUIT,
    IS_CUE_BID,
    IS_NEW_SUIT,
    IS_NON_JUMP,
    IS_SINGLE_JUMP,
    OPPS_STOPPED,
    dummy_points,
    fit,
    is_jump,
    pair_points,
    points,
    raise_partner,
    shape,
)
from bridgit.engine import PositionCalls, partner_bids, properties, shows
from bridgit.model import PASS, Bid, Strain, Suit

from . import overcalls, slam

_NEW_SUIT_1_LEVEL = (6, 40)
_NEW_SUIT_2_LEVEL = (11, 40)
_TO_1NT = (6, 10)
_PAIR_TO_2NT = (23, 24)
_PAIR_TO_3NT = (25, 31)
_WEAK_JUMP_RAISE = (0, 8)
_RAISE = (6, 10)
_CUE_BID = (11, 40)


def first_bid(ps):
    choices = PositionCalls(ps)
    partner_bid = ps.partner.last_call
    if not isinstance(partner_bid, Bid) or partner_bid.suit is None:
        return choices
    partner_suit = partner_bid.suit

    one_h, one_s = Bid(1, Suit.HEARTS), Bid(1, Suit.SPADES)
    one_nt, two_nt, three_nt = (Bid(level, Strain.NOTRUMP) for level in (1, 2, 3))
    two_c, two_d, two_h, two_s = two_level = [Bid(2, suit) for suit in Suit]
    three_level = [Bid(3, suit) for suit in Suit]
    four_c, four_d, four_h, four_s = (Bid(4, suit) for suit in Suit)

    weak = dummy_points(_WEAK_JUMP_RAISE)
    new = points(_NEW_SUIT_2_LEVEL)
    one = points(_NEW_SUIT_1_LEVEL)
    choices.add_rules([
        partner_bids(overcalls.second_bid),
        # A weak jump to game comes before a simple raise (law of total tricks).
        shows(four_c, is_jump(1, 2), fit(10), weak),
        shows(four_d, is_jump(1, 2, 3), fit(10), weak),
        shows(four_h, is_jump(1, 2, 3), fit(10), weak),
        shows(four_s, is_jump(1, 2, 3), fit(10), weak),
        # Support for partner.
        *[shows(b, raise_partner(), dummy_points(_RAISE)) for b in (two_d, two_h, two_s)],
        shows(one_h, one, shape(5), GOOD_PLUS_SUIT),
        shows(one_h, one, shape(6, 11)),
        shows(one_s, one, shape(5), GOOD_PLUS_SUIT),
        shows(one_s, one, shape(6, 11)),
        shows(two_c, IS_NEW_SUIT, new, shape(5), GOOD_PLUS_SUIT),
        shows(two_c, IS_NEW_SUIT, new, shape(6, 11)),
        shows(two_d, IS_NEW_SUIT, new, shape(5), GOOD_PLUS_SUIT),
        shows(two_d, IS_NEW_SUIT, new, shape(6, 11)),
        shows(two_h, IS_NEW_SUIT, IS_NON_JUMP, new, shape(5), GOOD_PLUS_SUIT),
        shows(two_h, IS_NEW_SUIT, IS_NON_JUMP, new, shape(6, 11)),
        shows(two_s, IS_NEW_SUIT, IS_NON_JUMP, new, shape(5), GOOD_PLUS_SUIT),
        shows(two_s, IS_NEW_SUIT, IS_NON_JUMP, new, shape(6, 11)),
        properties(two_level, forcing_1_round=True, only_if=IS_CUE_BID),
        *[
            shows(b, IS_CUE_BID, fit(partner_suit), dummy_points(_CUE_BID))
            for b in two_level
        ],
        *[shows(b, IS_SINGLE_JUMP, fit(9), weak) for b in three_level],
        # No-trump is last, every fit bid has priority.
        shows(one_nt, OPPS_STOPPED, points(_TO_1NT)),
        shows(two_nt, OPPS_STOPPED, pair_points(_PAIR_TO_2NT)),
        shows(three_nt, OPPS_STOPPED, pair_points(_PAIR_TO_3NT)),
    ])
    choices.add_rules(slam.initiate_blackwood(ps))
    choices.add_pass_rule()
    return choices


def second_bid(ps):
    four_c, four_d, four_h, four_s = (Bid(4, suit) for suit in Suit)
    return [
        shows(four_c, fit(), pair_points((26, 28))),
        shows(four_d, fit(), pair_points((26, 28))),
        shows(four_h, fit(), pair_points((26, 31))),
        shows(four_s, fit(), pair_points((26, 31))),
        shows(PASS),
    ]
