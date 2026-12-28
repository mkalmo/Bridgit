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
from bridgit.model import PASS, SUITS, Bid, Strain, Suit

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
_INVITE = points(11, 12)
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
        *_when_nothing_else_fits(ps),
    ])
    return choices


def _when_nothing_else_fits(ps):
    """Opener must not pass a new suit at the one level."""
    opened, response = ps.last_call.suit, ps.partner.bid
    if response is None or response.suit is None or response.level > 1:
        return []
    return [
        # A 6-card major too strong for the rules above.
        *[shows(b, IS_REBID, shape(6, 11), points(20, 20)) for b in (_3H, _3S)],
        *[shows(b, IS_REBID, shape(6, 11), points(21, 21)) for b in (_4H, _4S)],
        *([shows(_3NT, shape(opened, 6, 11), points(_JUMP_SHIFT))] if opened.is_minor else []),
        # Too weak to reverse with 5-4-2-2, or a singleton in partner's suit.
        shows(_1NT, *[shape(suit, 2, 5) for suit in SUITS], _MINIMUM),
        *[shows(b, IS_REBID, shape(5), _MINIMUM) for b in (_2C, _2D)],
    ]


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
    """After a suit at the one level the bids are natural: 6-10 points sign off, 11-12
    invite and 13+ bid game. From the SAYC booklet, "Subsequent bidding by responder",
    https://www.bridgewebs.com/withbill/SAYC%20Annotated.pdf, with the ranges of the
    first response."""
    mine, rebid = ps.last_call, ps.partner.bid
    opened = ps.partner.get_bid_history(1)
    if mine.level > 1 or mine.suit is None or rebid == _2NT:
        return _general_second_bid(ps)
    if rebid >= _3NT:
        return [*_slam_tries(ps), shows(PASS)]
    if rebid.suit == mine.suit:
        return _after_raise(ps, mine.suit, jump=rebid.level > 2)
    if rebid.suit == opened.suit and rebid.level == 3:
        return _after_jump_rebid(ps)
    if rebid.suit is not None and rebid.suit != opened.suit:
        if rebid.jump_over(mine) > 0:
            return _go_to_game(ps)
        if rebid.level == 2 and rebid.suit > opened.suit:
            return _after_reverse(ps)
    return _after_limited_rebid(ps, mine.suit, rebid, opened.suit)


def _slam_tries(ps):
    return [*slam.initiate_blackwood(ps), *slam.initiate_gerber(ps)]


def _after_raise(ps, suit, jump):
    """Opener has raised with 12-16 points, or 17-18 with a jump."""
    game = points(8 if jump else 13, 40)
    invite = [] if jump else [shows(Bid(3, suit) if suit.is_major else _2NT, _INVITE)]
    return [
        partner_bids(_answer_to_invitation),
        *_slam_tries(ps),
        shows(Bid(4, suit) if suit.is_major else _3NT, game),
        *invite,
        shows(PASS),
    ]


def _after_limited_rebid(ps, own, rebid, opened):
    """Opener has 12-16 points, or up to 18 with a new suit."""
    sign_off = points(_MINIMUM_HAND)
    game = points(13, 40)
    rules = [partner_bids(_third_bid), *_slam_tries(ps)]
    # Opener's majors first.
    for suit in {opened, rebid.suit}:
        if suit is not None and suit.is_major:
            rules += [
                shows(Bid(4, suit), FIT_8_PLUS, dummy_points(13, 40)),
                shows(Bid(3, suit), FIT_8_PLUS, dummy_points(11, 12)),
                shows(Bid(2, suit), FIT_8_PLUS, dummy_points(0, 10)),
            ]
    if own.is_major:
        rules += [
            shows(Bid(4, own), shape(6, 11), points(14, 40)),
            shows(Bid(3, own), shape(6, 11), points(_MEDIUM_HAND)),
            shows(Bid(2, own), shape(6, 11), sign_off),
        ]
        # After 1NT responder places the contract.
        if rebid != _1NT:
            # A second suit is forcing.
            rules += [
                shows(b, IS_NEW_SUIT, IS_NON_JUMP, NOT_BALANCED, shape(4, 6),
                      shape(own, 5, 11), game)
                for b in (_2D, _2H, _3C, _3D, _3H)
            ]
    rules.append(shows(_2NT, BALANCED, _INVITE))
    if rebid.suit is not None and rebid.suit.is_minor:
        rules.append(shows(Bid(3, rebid.suit), FIT_8_PLUS, _INVITE))
    rules += [shows(_2NT, _INVITE), shows(_3NT, game)]
    # Back to opener's first suit.
    if opened == HEARTS and rebid.suit != HEARTS:
        rules.append(shows(_2H, shape(2, 3), sign_off))
    if opened == DIAMONDS and rebid == _2C:
        rules.append(shows(_2D, shape(3, 6), shape(CLUBS, 0, 2), sign_off))
    return [*rules, shows(_1NT, sign_off), shows(PASS)]


def _general_second_bid(ps):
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
    """Opener has 17+ points and 5-4 or longer."""
    own = ps.last_call.suit
    game = points(8, 40)
    rules = [partner_bids(_after_reverse_minimum), *_slam_tries(ps)]
    if own is not None and own.is_major:
        # Opener can pass this.
        rules += [
            shows(Bid(2, own), shape(6, 11), points(6, 9)),
            shows(Bid(4, own), shape(6, 11), points(10, 40)),
        ]
    return [
        *rules,
        shows(_4H, FIT_8_PLUS, game),
        shows(_4S, FIT_8_PLUS, game),
        shows(_3NT, game),
        shows(_3H, FIT_8_PLUS),
        shows(_2NT),
    ]


def _after_jump_rebid(ps):
    """Opener has 17-19 points and 6 cards."""
    game = points(8, 40)
    return [
        partner_bids(_go_to_game),
        *_slam_tries(ps),
        shows(_4H, FIT_8_PLUS, game),
        shows(_4S, FIT_8_PLUS, game),
        *[shows(b, IS_REBID, shape(6, 11), game) for b in (_4H, _4S)],
        shows(_3NT, game),
        shows(PASS),
    ]


# ---- Opener's third bid

def _go_to_game(ps):
    """After a 2/1 bid and responder's second bid: on to game, but not past it."""
    slam_tries = _slam_tries(ps)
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
    maximum = points(8, 10)
    return [
        partner_bids(_leave_it),
        shows(_4H, FIT_8_PLUS, maximum),
        shows(_4S, FIT_8_PLUS, maximum),
        shows(_3NT, maximum),
        shows(PASS),
    ]


def _after_reverse_minimum(ps):
    """Responder has 6-7 points, or has bid game."""
    if ps.contract.bid >= _3NT:
        return [*_slam_tries(ps), shows(PASS)]
    game = points(19, 21)
    return [
        partner_bids(_leave_it),
        shows(_4H, FIT_8_PLUS, game),
        shows(_4S, FIT_8_PLUS, game),
        shows(_3NT, game),
        shows(PASS),
    ]


def _third_bid(ps):
    if _is_new_suit(ps):
        return _answer_to_new_suit(ps)
    if ps.partner.bid > _2S:
        return _answer_to_invitation(ps)
    # 17-18 points opposite a sign-off without a fit.
    try_again = []
    if ps.partner.bid.suit in (None, ps.opening_bid.suit):
        try_again = [
            *[partner_bids(b, _after_jump_rebid) for b in (_3H, _3S)],
            *[shows(b, IS_REBID, shape(5, 6), _MEDIUM_OR_BETTER) for b in (_3H, _3S)],
            partner_bids(_2NT, _accept_with_a_maximum),
            shows(_2NT, points(17, 18)),
        ]
    return [
        shows(_1NT, BALANCED, points(_REBID_1NT)),
        partner_bids(_2NT, _accept_with_a_maximum),
        shows(_2NT, BALANCED, points(_REBID_2NT)),
        *try_again,
        *compete.comp_bids(ps),
    ]


def _is_new_suit(ps):
    """Whether responder's second bid is a suit that neither had bid. After 1NT it is
    not forcing."""
    bid = [ps.opening_bid.suit, ps.partner.get_bid_history(1).suit, ps.last_call.suit]
    return ps.last_call.suit is not None and ps.partner.bid.suit not in (None, *bid)


def _answer_to_new_suit(ps):
    """Responder's second new suit is forcing."""
    major, new = ps.partner.get_bid_history(1).suit, ps.partner.bid.suit
    rules = [partner_bids(_go_to_game)]
    if new.is_major:
        # After 1NT it is at least five cards.
        rules.append(shows(Bid(4, new), shape(3 if major is None else 4, 6)))
    if major is not None and major.is_major:
        rules += [
            shows(b, IS_NON_JUMP, shape(3))
            for b in (Bid(2, major), Bid(3, major))
        ]
    return [
        *rules,
        *[shows(b, IS_REBID, IS_NON_JUMP, shape(6, 11)) for b in (_2H, _2S, _3H, _3S)],
        shows(_3NT, points(14, 21)),
        shows(_2NT),
        shows(_3NT),
        shows(PASS),
    ]


def _answer_to_invitation(ps):
    """Responder has 11-12 points, or has bid game."""
    bid = ps.partner.bid
    if bid.level == 4 and bid.suit in (CLUBS, DIAMONDS):
        return [shows(Bid(5, bid.suit), points(14, 21)), shows(PASS)]
    if bid >= _3NT:
        return [partner_bids(_leave_it), *_slam_tries(ps), shows(PASS)]
    # Shortness counts when responder's own suit has been raised.
    raised = ps.last_call.suit is not None and ps.last_call.suit == bid.suit
    game = points(14, 21)
    rules = [partner_bids(_leave_it)]
    if bid == _2NT:
        major = ps.partner.get_bid_history(1).suit
        if major is not None and major.is_major:
            offer = Bid(3, major)
            rules += [
                partner_bids(offer, _choose_major_or_notrump),
                shows(offer, IS_PARTNERS_SUIT, shape(3), game),
            ]
    else:
        rules += [
            shows(b, FIT_8_PLUS, dummy_points(14, 40) if raised else game)
            for b in (_4H, _4S)
            if b.suit == bid.suit
        ]
    return [*rules, shows(_3NT, game), shows(PASS)]


def _choose_major_or_notrump(ps):
    return [
        *[shows(b, IS_PARTNERS_SUIT, FIT_8_PLUS) for b in (_4H, _4S)],
        shows(_3NT),
    ]
