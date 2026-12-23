"""Overcall.cs, the calls of the player who overcalled."""

from bridgit.constraints import (
    DECENT_PLUS_SUIT,
    GOOD_PLUS_SUIT,
    IS_NON_JUMP,
    IS_NOT_CUE_BID,
    IS_NOT_REBID,
    IS_REBID,
    IS_SINGLE_JUMP,
    OPPS_STOPPED,
    fit,
    is_jump,
    pair_points,
    points,
    shape,
)
from bridgit.engine import PositionCalls, partner_bids, partner_choices, shows
from bridgit.model import PASS, Bid, Strain, Suit

from . import advances, doubles, notrump

_LESS_THAN_OVERCALL = (0, 17)
_ONE_LEVEL = (7, 17)
_STRONG_TWO_LEVEL = (13, 17)
_WEAK_TWO_LEVEL = (7, 11)
_WEAK_THREE_LEVEL = (7, 11)
_SUPPORT_ADVANCER = (12, 17)


def position_calls(ps):
    choices = PositionCalls(ps)
    choices.add_rules(suit_overcall)
    choices.add_rules(notrump.strong_overcall)
    choices.add_rules(doubles.initiate_takeout)
    choices.add_rules(notrump.balancing_overcall)
    choices.add_pass_rule(points(_LESS_THAN_OVERCALL))
    return choices


def suit_overcall(ps):
    clubs, diamonds, hearts, spades = Suit
    rules = [partner_choices(advances.first_bid)]
    # A weak jump overcall comes first with a good suit and few points.
    rules += [
        shows(Bid(2, s), IS_SINGLE_JUMP, IS_NOT_CUE_BID, points(_WEAK_TWO_LEVEL), shape(6),
              GOOD_PLUS_SUIT)
        for s in (diamonds, hearts, spades)
    ]
    rules.append(
        shows(Bid(3, clubs), IS_SINGLE_JUMP, IS_NOT_CUE_BID, points(_WEAK_THREE_LEVEL),
              shape(7), DECENT_PLUS_SUIT)
    )
    rules += [
        shows(Bid(3, s), is_jump(1, 2), IS_NOT_CUE_BID, points(_WEAK_THREE_LEVEL), shape(7),
              DECENT_PLUS_SUIT)
        for s in (diamonds, hearts, spades)
    ]
    # Highest suit first, so that it wins with two.
    one_level = (spades, hearts, diamonds)
    rules += [shows(Bid(1, s), points(_ONE_LEVEL), shape(6, 10)) for s in one_level]
    rules += [shows(Bid(1, s), points(_ONE_LEVEL), shape(5), DECENT_PLUS_SUIT) for s in one_level]
    rules += [shows(Bid(1, s), points(10, 16), shape(5)) for s in one_level]
    rules += [
        shows(Bid(2, s), IS_NON_JUMP, IS_NOT_CUE_BID, points(_STRONG_TWO_LEVEL), shape(5, 11))
        for s in one_level
    ]
    rules.append(
        shows(Bid(2, clubs), IS_NOT_CUE_BID, points(_STRONG_TWO_LEVEL), shape(5, 11))
    )
    return rules


def second_bid(ps):
    two_h, two_s = Bid(2, Suit.HEARTS), Bid(2, Suit.SPADES)
    three_level = [Bid(3, suit) for suit in Suit]
    support = (IS_NOT_REBID, fit(), IS_NON_JUMP, points(_SUPPORT_ADVANCER))
    return [
        partner_bids(advances.second_bid),
        *[shows(bid, *support) for bid in (two_h, two_s, *three_level)],
        shows(two_h, IS_REBID, shape(6, 10)),
        shows(two_s, IS_REBID, shape(6, 10)),
        *[shows(bid, IS_REBID, shape(6, 10), IS_NON_JUMP) for bid in three_level],
        shows(Bid(3, Strain.NOTRUMP), OPPS_STOPPED, pair_points((25, 30))),
        shows(PASS),
    ]
