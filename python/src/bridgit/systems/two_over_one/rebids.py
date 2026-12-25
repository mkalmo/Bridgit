"""OpenBid2.cs, RespondBid2.cs and OpenBid3.cs: the second and third bids after
a suit opening."""

from bridgit.constraints import (
    BALANCED,
    EXCELLENT_PLUS_SUIT,
    FIT_8_PLUS,
    GOOD_PLUS_SUIT,
    IS_FORCED_TO_BID,
    IS_JUMP_SHIFT,
    IS_NEW_SUIT,
    IS_NON_JUMP,
    IS_NOT_REBID,
    IS_NOT_REVERSE,
    IS_PARTNERS_SUIT,
    IS_REBID,
    IS_REVERSE_BID,
    NOT_BALANCED,
    REVERSE_SHAPE,
    dummy_points,
    high_card_points,
    is_last_bid,
    is_opening_bid,
    pair_points,
    points,
    raise_partner,
    shape,
)
from bridgit.engine import PositionCalls, partner_bids, partner_choices, properties, shows
from bridgit.model import PASS, Bid, Strain, Suit

from . import compete, slam

CLUBS, DIAMONDS, HEARTS, SPADES = Suit

_1H, _1S, _1NT = Bid(1, HEARTS), Bid(1, SPADES), Bid(1, Strain.NOTRUMP)
_2C, _2D, _2H, _2S, _2NT = (Bid(2, strain) for strain in Strain)
_3C, _3D, _3H, _3S, _3NT = (Bid(3, strain) for strain in Strain)
_4H, _4S = Bid(4, HEARTS), Bid(4, SPADES)

_MINIMUM = points(12, 16)
_CANT_JUMP_SHIFT = points(12, 18)
_DUMMY_MINIMUM = dummy_points(12, 16)
_MEDIUM = points(17, 18)
_DUMMY_MEDIUM = dummy_points(17, 18)
# Can be more than 21 when counted as dummy.
_DUMMY_MAXIMUM = dummy_points(19, 26)
_MEDIUM_OR_BETTER = points(17, 21)
_REBID_1NT = (12, 15)
_REBID_2NT = (18, 20)
_LESS_THAN_JUMP_SHIFT = (12, 18)
_JUMP_SHIFT = (19, 21)
_PAIR_GAME_INVITE = (23, 24)
_PAIR_GAME = (25, 31)

_MINIMUM_HAND = (6, 10)
_MEDIUM_HAND = (11, 13)
_RAISE_TO_4M = (13, 16)
# After a 2/1 bid 3NT is a minimum and 2NT is stronger.
_TWO_OVER_ONE_EXTRAS = (16, 40)


# ---- Opener's second bid

def responder_changed_suits(ps):
    choices = PositionCalls(ps)
    big_rebid = [_2H, _2S, _3C, _3D, _3H, _3S]
    choices.add_rules([
        partner_bids(second_bid),
        # Partner's major with a known fit.
        shows(_2H, raise_partner(), _DUMMY_MINIMUM),
        shows(_2S, raise_partner(), _DUMMY_MINIMUM),
        shows(_3H, raise_partner(jump=1), _DUMMY_MEDIUM),
        shows(_3S, raise_partner(jump=1), _DUMMY_MEDIUM),
        shows(_4H, raise_partner(jump=2), _DUMMY_MAXIMUM),
        shows(_4S, raise_partner(jump=2), _DUMMY_MAXIMUM),
        shows(_1H, shape(4, 6)),
        shows(_1S, shape(4, 6)),
        shows(_2D, raise_partner(), _MINIMUM),
        shows(_3D, raise_partner(jump=1), _MEDIUM),
        # A big balanced hand is better shown with 2NT than by forcing.
        shows(_2NT, BALANCED, points(_REBID_2NT)),
        # Otherwise a big hand makes a forcing bid: reverse if possible.
        properties([_2D, _2H, _2S], forcing_1_round=True, only_if=IS_REVERSE_BID),
        shows(_2D, IS_REVERSE_BID, REVERSE_SHAPE, _MEDIUM_OR_BETTER),
        shows(_2H, IS_REVERSE_BID, REVERSE_SHAPE, _MEDIUM_OR_BETTER),
        shows(_2S, IS_REVERSE_BID, REVERSE_SHAPE, _MEDIUM_OR_BETTER),
        # A new suit.
        shows(_2H, IS_NEW_SUIT, IS_NOT_REVERSE, NOT_BALANCED, _MINIMUM, shape(4, 6)),
        shows(_2C, IS_NEW_SUIT, NOT_BALANCED, _CANT_JUMP_SHIFT, shape(4, 6)),
        shows(_2D, IS_NEW_SUIT, IS_NOT_REVERSE, NOT_BALANCED, _CANT_JUMP_SHIFT, shape(4, 6)),
        # A 6-card suit again.
        *[shows(b, IS_REBID, shape(6, 11), _MINIMUM) for b in (_2C, _2D, _2H, _2S)],
        *[shows(b, IS_REBID, shape(6, 11), _MEDIUM) for b in (_3C, _3D, _3H, _3S)],
        shows(_2H, is_last_bid(_1S), shape(4, 6), points(_LESS_THAN_JUMP_SHIFT)),
        shows(_3H, is_last_bid(_1S), shape(4, 5), points(_JUMP_SHIFT)),
        properties(big_rebid, forcing_to_game=True, only_if=IS_JUMP_SHIFT),
        *[shows(b, IS_JUMP_SHIFT, shape(4, 6), points(_JUMP_SHIFT)) for b in big_rebid],
        # Very strong with no way to reverse or jump shift: bid our own suit high.
        shows(_4H, IS_REBID, EXCELLENT_PLUS_SUIT, shape(7, 11), points(20, 21)),
        shows(_3H, IS_REBID, shape(6, 11), points(17, 19)),
        shows(_4S, IS_REBID, EXCELLENT_PLUS_SUIT, shape(7, 11), points(20, 21)),
        shows(_3S, IS_REBID, shape(6, 11), points(17, 19)),
        shows(_1NT, BALANCED, points(_REBID_1NT)),
    ])
    return choices


def two_over_one(ps):
    partner_suit = ps.partner.bid.suit
    choices = PositionCalls(ps)
    choices.add_rules([
        partner_choices(_second_bid_after_two_over_one),
        # These agree trumps, so responder must play there.
        properties(_3H, agree_trump=True, only_if=IS_REBID),
        properties(_3S, agree_trump=True, only_if=IS_REBID),
        *[
            rule
            for bid in (_3H, _3S)
            for rule in (
                shows(bid, IS_REBID, shape(7), EXCELLENT_PLUS_SUIT),
                shows(bid, IS_REBID, shape(8), GOOD_PLUS_SUIT),
                shows(bid, IS_REBID, shape(9, 11)),
            )
        ],
        properties([_3H, _4H], agree_trump=True, only_if=IS_PARTNERS_SUIT),
        shows(_3H, IS_PARTNERS_SUIT, shape(3, 7), points(14, 40)),
        shows(_4H, IS_PARTNERS_SUIT, shape(3, 7), points(12, 13)),
        # Any new 4-card major. There are no reverses here.
        shows(_2H, IS_NEW_SUIT, shape(4, 6)),
        shows(_2S, IS_NEW_SUIT, shape(4, 6)),
        shows(Bid(3, partner_suit), FIT_8_PLUS),
        shows(_2NT, BALANCED),
        shows(_2D, IS_REBID, shape(6, 11)),
        shows(_2H, IS_REBID, shape(6, 8)),
        shows(_2S, IS_REBID, shape(6, 8)),
        shows(_3C, IS_REBID, shape(6, 11)),
        shows(_2D, IS_NEW_SUIT, shape(4, 6)),
        shows(_3C, IS_NEW_SUIT, shape(4, 6)),
        shows(_3D, IS_NEW_SUIT, IS_NON_JUMP, shape(4, 6)),
    ])
    return choices


def responder_passed_in_competition(ps):
    return PositionCalls(ps).add_rules([
        *[shows(b, IS_REBID, shape(6, 11), _MINIMUM) for b in (_2C, _2D, _2H, _2S)],
        *[shows(b, IS_REBID, shape(6, 11), _MEDIUM_OR_BETTER) for b in (_3C, _3D, _3H, _3S)],
        shows(PASS),
    ])


def semi_forcing_notrump(ps):
    """Forcing except with a flat minimum: "One No Trump Semi-Forcing", R. Hertzog,
    https://www.bridgewebs.com/villages/1NT%20Semi-Forcing.pdf"""
    new_suits = [_3C, _3D] if ps.bid == _1H else [_3C, _3D, _3H]
    return PositionCalls(ps).add_rules([
        # 15-17 high-card points and balanced would have opened 1NT.
        shows(PASS, BALANCED, points(12, 15)),
        shows(_2NT, BALANCED, high_card_points(18, 19), points(19, 20)),
        properties(new_suits, partner_bids(_go_to_game).partner_bids, forcing_to_game=True),
        *[shows(b, IS_JUMP_SHIFT, shape(4, 6), points(_JUMP_SHIFT)) for b in new_suits],
        properties(_2S, partner_bids(_after_reverse).partner_bids, forcing_1_round=True,
                   only_if=IS_REVERSE_BID),
        shows(_2S, IS_REVERSE_BID, shape(4, 6), _MEDIUM_OR_BETTER),
        partner_bids(_3H, _after_jump_rebid),
        partner_bids(_3S, _after_jump_rebid),
        *[shows(b, IS_REBID, shape(7, 11), _MEDIUM_OR_BETTER) for b in (_4H, _4S)],
        *[shows(b, IS_REBID, shape(6), points(20, 21)) for b in (_4H, _4S)],
        *[shows(b, IS_REBID, shape(6), points(17, 19)) for b in (_3H, _3S)],
        *[partner_bids(b, _after_new_suit) for b in (_2C, _2D)],
        *[shows(b, IS_NEW_SUIT, shape(4, 6), points(12, 18)) for b in (_2C, _2D)],
        *([partner_bids(_2H, _after_new_suit)] if ps.bid == _1S else []),
        shows(_2H, IS_NEW_SUIT, shape(4, 6), points(12, 18)),
        *[shows(b, IS_REBID, shape(6, 11), points(12, 16)) for b in (_2C, _2D, _2H, _2S)],
        # 4 spades and 5 hearts, too weak to reverse.
        shows(PASS, _MINIMUM),
    ])


def minor_invited_to_game(ps):
    """After 1C or 1D and 2NT, 11-12 points."""
    return PositionCalls(ps).add_rules([
        partner_bids(_leave_it),
        *slam.initiate_gerber(ps),
        shows(_3NT, points(14, 21)),
        *[shows(b, IS_REBID, shape(6, 11), points(12, 13)) for b in (_3C, _3D)],
        shows(PASS, points(12, 13)),
    ])


def responder_bid_notrump(ps):
    return ps.pair_state.system.get_position_calls(ps)


def responder_raised_minor(ps):
    return PositionCalls(ps).add_rules(compete.comp_bids)


def responder_raised_major(ps):
    choices = PositionCalls(ps)
    choices.add_rules(slam.initiate_blackwood)
    choices.add_rules([
        partner_bids(_3H, _opener_invited_game),
        partner_bids(_3S, _opener_invited_game),
        shows(_3H, FIT_8_PLUS, pair_points(_PAIR_GAME_INVITE)),
        shows(_3S, FIT_8_PLUS, pair_points(_PAIR_GAME_INVITE)),
        shows(_4H, FIT_8_PLUS, pair_points(_PAIR_GAME)),
        shows(_4S, FIT_8_PLUS, pair_points(_PAIR_GAME)),
    ])
    return choices


# ---- Responder's second bid

def second_bid(ps):
    minimum, medium = points(_MINIMUM_HAND), points(_MEDIUM_HAND)
    raise_bid = (FIT_8_PLUS, IS_NOT_REBID)
    return [
        partner_bids(_third_bid),
        # Opener could have bid 1S.
        shows(_2S, raise_partner(), minimum),
        shows(_3S, raise_partner(jump=1), medium),
        shows(_4S, raise_partner(jump=1), points(_RAISE_TO_4M)),
        *[shows(b, IS_REBID, shape(6, 11), minimum) for b in (_2C, _2D, _2H, _2S)],
        *[shows(b, IS_REBID, shape(6, 11), medium) for b in (_3C, _3D, _3H, _3S)],
        shows(_1NT, minimum),
        *[shows(b, *raise_bid, IS_FORCED_TO_BID, minimum) for b in (_2C, _2D, _2H, _2S)],
        *[
            shows(b, *raise_bid, IS_NON_JUMP, IS_FORCED_TO_BID, minimum)
            for b in (_3C, _3D, _3H, _3S)
        ],
        *compete.comp_bids(ps),
    ]


def _opener_invited_game(ps):
    return [
        shows(_4H, FIT_8_PLUS, pair_points(_PAIR_GAME)),
        shows(_4S, FIT_8_PLUS, pair_points(_PAIR_GAME)),
        shows(PASS),
    ]


def _second_bid_after_two_over_one(ps):
    """Larry Cohen, "Two-Over-One GF", parts 10 and 11: natural bids, never passing
    below game, with a jump to game as the weakest action."""
    choices = PositionCalls(ps)
    trump = ps.pair_state.trump_suit
    if trump is None:
        # The 2/1 bid may have been made with support for opener's major.
        jumps = (IS_PARTNERS_SUIT, IS_NON_JUMP, FIT_8_PLUS, dummy_points(14, 40))
        support = (IS_PARTNERS_SUIT, FIT_8_PLUS)
        choices.add_rules([
            partner_bids(_go_to_game),
            properties([_2H, _2S, _3H, _3S, _4H, _4S], agree_trump=True,
                       only_if=IS_PARTNERS_SUIT),
            shows(_4H, *support, dummy_points(12, 13)),
            shows(_4S, *support, dummy_points(12, 13)),
            shows(_2H, *support, dummy_points(14, 40)),
            shows(_2S, *support, dummy_points(14, 40)),
            shows(_3H, *jumps),
            shows(_3S, *jumps),
        ])
    # Blackwood comes last, control-showing bids have priority.
    choices.add_rules(slam.initiate_blackwood)
    if not (ps.rho.passed or ps.rho.doubled):
        return choices.add_rules(compete.comp_bids)
    if trump is not None:
        return choices.add_rules([shows(Bid(4, trump)), shows(PASS)])
    return choices.add_rules([
        partner_bids(_go_to_game),
        shows(_2H, IS_NEW_SUIT, shape(4, 6)),
        shows(_2S, IS_NEW_SUIT, shape(4, 6)),
        shows(_3C, IS_PARTNERS_SUIT, IS_NON_JUMP, shape(4, 11), FIT_8_PLUS),
        shows(_3D, IS_PARTNERS_SUIT, IS_NON_JUMP, shape(4, 11), FIT_8_PLUS),
        *[shows(b, IS_REBID, IS_NON_JUMP, shape(6, 11)) for b in (_3C, _3D, _3H)],
        shows(_2NT, BALANCED, points(_TWO_OVER_ONE_EXTRAS)),
        shows(_3NT),
    ])


# After 1H or 1S and 1NT, 6-12 points

def _after_new_suit(ps):
    """Opener has 12-18 points and a second suit."""
    invite, weak = points(10, 12), points(6, 9)
    return [
        partner_bids(_over_preference_or_invitation),
        *[shows(b, IS_PARTNERS_SUIT, FIT_8_PLUS, invite) for b in (_3S, _3H, _3C, _3D)],
        shows(_2NT, invite),
        # Back to the first suit, often with two cards.
        *[
            shows(b, is_opening_bid(first), shape(2, 3), weak)
            for b, first in ((_2H, _1H), (_2S, _1S))
        ],
        shows(PASS),
    ]


def _after_reverse(ps):
    """Opener has 17+ points, 5 hearts and 4 spades."""
    return [
        partner_bids(_after_reverse_minimum),
        shows(_4H, FIT_8_PLUS, points(8, 12)),
        shows(_3NT, points(8, 12)),
        shows(_3H, FIT_8_PLUS),
        shows(_2NT),
    ]


def _after_jump_rebid(ps):
    """Opener has 17-19 points and 6 cards."""
    return [
        shows(_4H, FIT_8_PLUS, points(8, 12)),
        shows(_4S, FIT_8_PLUS, points(8, 12)),
        shows(_3NT, points(8, 12)),
        shows(PASS),
    ]


# ---- Opener's third bid

def _go_to_game(ps):
    """After a 2/1 bid and responder's second bid: on to game, but not past it."""
    slam_tries = [*slam.initiate_blackwood(ps), *slam.initiate_gerber(ps)]
    if ps.contract.bid >= _3NT:
        return [*slam_tries, shows(PASS)]
    return [
        # Responder leaves the game in, or tries for slam.
        partner_bids(_go_to_game),
        *slam_tries,
        shows(_4H, FIT_8_PLUS),
        shows(_4S, FIT_8_PLUS),
        shows(_3NT),
    ]


def _leave_it(ps):
    return [shows(PASS)]


def _over_preference_or_invitation(ps):
    """Responder has 6-9 points after 2H or 2S, and 10-12 after anything higher."""
    if ps.contract.bid <= _2S:
        return [
            partner_bids(_accept_with_a_maximum),
            shows(_2NT, points(17, 18)),
            shows(PASS),
        ]
    game = points(15, 18)
    return [
        partner_bids(_leave_it),
        shows(_4H, FIT_8_PLUS, game),
        shows(_4S, FIT_8_PLUS, game),
        # 5-5: responder can have three hearts.
        partner_bids(_3H, _go_to_game),
        shows(_3H, IS_REBID, shape(5, 6), game),
        shows(_3NT, game),
        shows(PASS),
    ]


def _accept_with_a_maximum(ps):
    maximum = points(8, 9)
    return [
        shows(_4H, FIT_8_PLUS, maximum),
        shows(_4S, FIT_8_PLUS, maximum),
        shows(_3NT, maximum),
        shows(PASS),
    ]


def _after_reverse_minimum(ps):
    """Responder has 6-7 points, or has bid game."""
    if ps.contract.bid >= _3NT:
        return [*slam.initiate_blackwood(ps), shows(PASS)]
    game = points(19, 21)
    return [
        shows(_4H, FIT_8_PLUS, game),
        shows(_3NT, game),
        shows(PASS),
    ]


def _third_bid(ps):
    return [
        shows(_1NT, BALANCED, points(_REBID_1NT)),
        shows(_2NT, BALANCED, points(_REBID_2NT)),
        *compete.comp_bids(ps),
    ]
