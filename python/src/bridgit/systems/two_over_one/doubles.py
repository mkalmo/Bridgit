"""TakeoutDouble.cs and NegativeDouble.cs."""

from bridgit.constraints import (
    BALANCED,
    FIT_8_PLUS,
    IS_NON_JUMP,
    IS_SINGLE_JUMP,
    OPPS_STOPPED,
    RuleOf9,
    dummy_points,
    fit,
    is_bid_available,
    is_last_bid,
    not_,
    pair_points,
    points,
    raise_partner,
    rho,
    shape,
    takeout_suit,
)
from bridgit.engine import PositionCalls, convention, partner_bids, properties, shows
from bridgit.model import DOUBLE, PASS, SUITS, Bid, Strain, Suit

from . import compete, user_text

CLUBS, DIAMONDS, HEARTS, SPADES = Suit
NT = Strain.NOTRUMP

_1D, _1H, _1S, _1NT = (Bid(1, s) for s in (DIAMONDS, HEARTS, SPADES, NT))
_2C, _2D, _2H, _2S, _2NT = (Bid(2, strain) for strain in Strain)
_3C, _3D, _3H, _3S, _3NT = (Bid(3, strain) for strain in Strain)
_4H, _4S = Bid(4, HEARTS), Bid(4, SPADES)

# ---- Takeout doubles

_TAKEOUT_RANGE = (12, 16)
_STRONG_TAKEOUT = (17, 100)
_MINIMUM_TAKEOUT = (11, 16)
_MEDIUM_TAKEOUT = (17, 19)
_MAXIMUM_TAKEOUT = (20, 100)

_MIN_LEVEL = (0, 8)
_NOTRUMP_1 = (6, 10)
_NOTRUMP_2 = (11, 12)
_INVITE_LEVEL = (9, 11)
_GAME_LEVEL = (12, 40)
_GAME_3NT = (13, 40)


def initiate_takeout(ps):
    if not ps.is_opponents_contract or ps.opening_bid.strain == NT:
        return []
    if ps.contract.bid.level > 3:
        return []
    shapes = [
        shape(s, 0, 4) if ps.opps_pair_state.have_shown_suit(s) else shape(s, 3, 4)
        for s in SUITS
    ]
    return [
        properties(DOUBLE, _respond_to_takeout, convention=user_text.TAKEOUT_DOUBLE,
                   forcing_1_round=True),
        shows(DOUBLE, points(_STRONG_TAKEOUT)),
        shows(DOUBLE, points(_TAKEOUT_RANGE), is_bid_available(4, CLUBS), *shapes),
    ]


def _respond_to_takeout(ps):
    suit = takeout_suit()
    low, invite, game = points(_MIN_LEVEL), points(_INVITE_LEVEL), points(_GAME_LEVEL)
    notrump = (BALANCED, OPPS_STOPPED)
    return PositionCalls(ps).add_rules([
        partner_bids(_doubler_rebid),
        shows(PASS, RuleOf9()),
        # TODO: For now the next level, whatever the points.
        shows(_1D, suit, low),
        shows(_1H, suit, low),
        shows(_1S, suit, low),
        shows(_1NT, *notrump, points(_NOTRUMP_1)),
        shows(_2C, suit, low),
        *[
            rule
            for bid in (_2D, _2H, _2S)
            for rule in (
                shows(bid, suit, IS_NON_JUMP, low),
                shows(bid, suit, IS_SINGLE_JUMP, invite),
            )
        ],
        shows(_2NT, *notrump, points(_NOTRUMP_2)),
        shows(_4H, suit, game),
        shows(_4S, suit, game),
        shows(_3NT, *notrump, points(_GAME_3NT)),
        shows(PASS, not_(rho(is_last_bid(PASS)))),
    ])


def _doubler_rebid(ps):
    medium = dummy_points(_MEDIUM_TAKEOUT)
    maximum = dummy_points(_MAXIMUM_TAKEOUT)
    strong = points(_MEDIUM_TAKEOUT)
    return [
        partner_bids(compete.comp_bids),
        shows(_4H, fit(), pair_points((25, 30))),
        shows(_4S, fit(), pair_points((25, 30))),
        shows(_2D, raise_partner(), medium),
        shows(_2H, raise_partner(), medium),
        shows(_2S, raise_partner(), medium),
        shows(_3C, raise_partner(), medium),
        *[
            rule
            for bid in (_3D, _3H, _3S)
            for rule in (
                shows(bid, raise_partner(), medium),
                shows(bid, raise_partner(jump=1), maximum),
            )
        ],
        *[shows(b, shape(5, 11), strong) for b in (_1H, _1S, _2C, _2D)],
        *[shows(b, IS_NON_JUMP, shape(5, 11), strong) for b in (_2H, _2S)],
        shows(PASS, points(_MINIMUM_TAKEOUT)),
    ]


# ---- Negative doubles

_RESPOND_1_LEVEL = (6, 40)
_NEW_SUIT_2_LEVEL = (13, 40)


def initiate_negative(ps):
    """For responder over an overcall. Only 1-level overcalls are covered."""
    bid = ps.contract.bid
    if bid is None or bid.level != 1 or bid.strain == NT:
        return []
    opened = ps.partner.last_call.suit
    one_level = points(_RESPOND_1_LEVEL)
    rules = [convention(DOUBLE, user_text.NEGATIVE_DOUBLE)]
    if bid.suit == DIAMONDS:
        rules.append(shows(DOUBLE, one_level, shape(HEARTS, 4), shape(SPADES, 4)))
    elif bid.suit == HEARTS:
        rules.append(shows(DOUBLE, one_level, shape(SPADES, 4)))
        rules.append(shows(_1S, one_level, shape(5, 11)))
    elif opened == HEARTS:
        rules.append(shows(DOUBLE, points(_NEW_SUIT_2_LEVEL), shape(CLUBS, 4, 9),
                           shape(DIAMONDS, 4, 9)))
    else:
        rules.append(shows(DOUBLE, one_level, shape(HEARTS, 4)))
        rules.append(shows(DOUBLE, points((6, 10)), shape(HEARTS, 5, 11)))
    return rules
