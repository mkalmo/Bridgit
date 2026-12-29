"""Respond.cs: the first answer to a suit opening."""

from bridgit.constraints import (
    DECENT_PLUS_SUIT,
    FIT_8_PLUS,
    FIT_9_PLUS,
    FLAT,
    IS_NON_JUMP,
    IS_SINGLE_JUMP,
    LONGEST_SUIT,
    OPPS_STOPPED,
    RuleOf17,
    dummy_points,
    fit,
    has_shown_suit,
    longer_or_equal_to,
    longer_than,
    longest_major,
    partner,
    points,
    shape,
)
from bridgit.engine import PositionCalls, partner_bids, partner_choices, properties, shows
from bridgit.model import PASS, REDOUBLE, SUITS, Bid, Strain, Suit

from . import doubles, jacoby_2nt, rebids, solid_suit, user_text

CLUBS, DIAMONDS, HEARTS, SPADES = Suit
NT = Strain.NOTRUMP

_1C, _1D, _1H, _1S, _1NT = (Bid(1, strain) for strain in Strain)
_2C, _2D, _2H, _2S, _2NT = (Bid(2, strain) for strain in Strain)
_3C, _3D, _3H, _3S, _3NT = (Bid(3, strain) for strain in Strain)
_4C, _4D, _4H, _4S = (Bid(4, suit) for suit in Suit)
_5C, _5D = Bid(5, CLUBS), Bid(5, DIAMONDS)

RESPOND_PASS = (0, 5)
RESPOND_1_LEVEL = (6, 40)
RAISE_1 = (6, 10)
LIMIT_RAISE = (11, 12)
NEW_SUIT_2_LEVEL = (13, 40)
LIMIT_RAISE_OR_BETTER = (11, 40)
RAISE_TO_3NT = (13, 16)
WEAK_4_LEVEL = (0, 10)
GAME_OR_BETTER = (13, 40)
WEAK_JUMP_RAISE = (0, 8)
MEDIUM_HAND = (11, 13)
RESPOND_REDOUBLE = (10, 40)
RESPOND_X_1_LEVEL = (6, 9)
RESPOND_X_JUMP = (0, 6)
MAX_PASSED = (10, 11)
WEAK_JUMP_SHIFT_POINTS = (0, 5)
WEAK_5_LEVEL = (0, 10)
RESPOND_1NT_OVER_MINOR = (6, 10)
RESPOND_2NT_OVER_MINOR = (11, 12)
RESPOND_3NT_OVER_CLUBS = (13, 17)
RESPOND_1NT_OVER_MAJOR = (6, 12)


def weak_jump_shift(open_suit):
    return [
        shows(Bid(level, suit), IS_SINGLE_JUMP, points(WEAK_JUMP_SHIFT_POINTS), shape(6, 10),
              DECENT_PLUS_SUIT)
        for suit in SUITS
        if suit != open_suit
        for level in (2, 3)
    ]


def one_club(ps):
    if not ps.rho.passed:
        return _opps_interfered(ps, CLUBS)
    choices = PositionCalls(ps)
    minor_raises = [_2C, _3C, _4C, _5C]
    raises_and_jumps = [
        # TODO: Inverted minors.
        properties(minor_raises, rebids.responder_raised_minor, agree_trump=True),
        shows(_2C, points(RAISE_1), shape(5), longest_major(3)),
        shows(_3C, points(LIMIT_RAISE), shape(5), longest_major(3)),
        shows(_5C, points(WEAK_5_LEVEL), shape(7, 10)),
        shows(_4C, points(WEAK_4_LEVEL), shape(6)),
    ]
    majors = [
        shows(_1H, points(RESPOND_1_LEVEL), shape(4), shape(SPADES, 0, 4)),
        shows(_1H, points(RESPOND_1_LEVEL), shape(5, 10), longer_than(SPADES)),
        shows(_1S, points(RESPOND_1_LEVEL), shape(4, 10), longer_or_equal_to(HEARTS)),
    ]
    if ps.is_passed_hand:
        choices.add_rules([
            partner_choices(rebids.responder_changed_suits),
            shows(_1D, points(RESPOND_1_LEVEL), shape(5, 10), longest_major(3)),
            *majors,
            *raises_and_jumps,
        ])
    else:
        choices.add_rules(solid_suit.bids)
        choices.add_rules([
            properties([_1D, _1H, _1S], rebids.responder_changed_suits, forcing_1_round=True),
            shows(_1D, points(RESPOND_1_LEVEL), shape(5, 10), longest_major(3)),
            shows(_1D, points(LIMIT_RAISE_OR_BETTER), shape(5, 10), longer_than(HEARTS),
                  longer_than(SPADES)),
            *majors,
            *raises_and_jumps,
        ])
    choices.add_rules(_notrump_responses_to_minor(CLUBS))
    choices.add_rules(weak_jump_shift(CLUBS))
    choices.add_pass_rule(points(RESPOND_PASS))
    return choices


def one_diamond(ps):
    if not ps.rho.passed:
        return _opps_interfered(ps, DIAMONDS)
    choices = PositionCalls(ps)
    choices.add_rules(solid_suit.bids)
    choices.add_rules([
        properties([_2D, _3D, _4D, _5D], rebids.responder_raised_minor, agree_trump=True),
        properties(_2C, rebids.two_over_one, forcing_to_game=True),
        properties([_1H, _1S], rebids.responder_changed_suits, forcing_1_round=True),
        # A 2/1 game force comes first, even with a 4-card major.
        shows(_2C, points(GAME_OR_BETTER), longest_major(4)),
        shows(_1H, points(RESPOND_1_LEVEL), shape(4), shape(SPADES, 0, 4)),
        shows(_1H, points(RESPOND_1_LEVEL), shape(5, 10), longer_than(SPADES)),
        shows(_1S, points(RESPOND_1_LEVEL), shape(4, 10), longer_or_equal_to(HEARTS)),
        shows(_2D, points(RAISE_1), shape(5), longest_major(3)),
        shows(_3D, points(LIMIT_RAISE), shape(5), longest_major(3)),
        shows(_5D, points(WEAK_5_LEVEL), shape(7, 10)),
        shows(_4D, points(WEAK_4_LEVEL), shape(6)),
    ])
    choices.add_rules(_notrump_responses_to_minor(DIAMONDS))
    choices.add_rules(weak_jump_shift(DIAMONDS))
    choices.add_rules([shows(PASS, points(RESPOND_PASS))])
    return choices


def one_heart(ps):
    if not ps.rho.passed:
        return _opps_interfered(ps, HEARTS)
    choices = PositionCalls(ps)
    raises = [_2H, _3H, _4H]
    if ps.is_passed_hand:
        choices.add_rules([
            partner_choices(rebids.responder_changed_suits),
            properties(raises, rebids.responder_raised_major, agree_trump=True),
            shows(_2H, dummy_points(RAISE_1), shape(3, 5)),
            shows(_3H, dummy_points(MEDIUM_HAND), shape(3, 5)),
            shows(_4H, points(WEAK_4_LEVEL), shape(5, 10)),
            shows(_1S, shape(4, 10), points(RESPOND_1_LEVEL), shape(HEARTS, 0, 3)),
            shows(_2C, points(MAX_PASSED), shape(5, 10)),
            shows(_2D, points(MAX_PASSED), shape(5, 10)),
            shows(_1NT, points(6, 10), shape(HEARTS, 0, 2), shape(SPADES, 0, 3)),
            shows(_2NT, points(11, 12), shape(HEARTS, 0, 2), shape(SPADES, 0, 3)),
        ])
    else:
        choices.add_rules(solid_suit.bids)
        choices.add_rules(jacoby_2nt.initiate)
        game, spades = GAME_OR_BETTER, shape(SPADES, 0, 4)
        dummy_game = dummy_points(HEARTS, game)
        choices.add_rules([
            partner_choices(rebids.responder_changed_suits),
            properties([_2C, _2D], rebids.two_over_one, forcing_to_game=True),
            shows(_2C, points(game), longer_than(DIAMONDS), spades),
            shows(_2C, points(game), shape(4), longer_or_equal_to(DIAMONDS), spades),
            shows(_2C, dummy_game, longer_than(DIAMONDS), spades),
            shows(_2C, dummy_game, shape(4), longer_or_equal_to(DIAMONDS), spades),
            shows(_2D, points(game), longer_or_equal_to(CLUBS), spades),
            shows(_2D, dummy_game, longer_or_equal_to(CLUBS), spades),
            properties(raises, rebids.responder_raised_major, agree_trump=True),
            shows(_2H, dummy_points(RAISE_1), shape(3, 5)),
            shows(_3H, dummy_points(MEDIUM_HAND), shape(4, 5)),
            shows(_4H, points(WEAK_4_LEVEL), shape(5, 10)),
            properties(_1S, forcing_1_round=True),
            shows(_1S, points(RESPOND_1_LEVEL), shape(4, 10), shape(HEARTS, 0, 3)),
            properties(_1NT, rebids.semi_forcing_notrump, announce=user_text.SEMI_FORCING),
            shows(_1NT, points(RESPOND_1NT_OVER_MAJOR), shape(HEARTS, 0, 3), shape(SPADES, 0, 3)),
            shows(_3NT, FLAT, points(RAISE_TO_3NT)),
        ])
        choices.add_rules(weak_jump_shift(HEARTS))
    choices.add_pass_rule(points(RESPOND_PASS))
    return choices


def one_spade(ps):
    if not ps.rho.passed:
        return _opps_interfered(ps, SPADES)
    choices = PositionCalls(ps)
    raises = [_2S, _3S, _4S]
    if ps.is_passed_hand:
        # TODO: This is where Drury would go.
        choices.add_rules([
            partner_choices(rebids.responder_changed_suits),
            properties(raises, rebids.responder_raised_major, agree_trump=True),
            shows(_2S, dummy_points(6, 10), shape(3, 5)),
            shows(_3S, dummy_points(11, 12), shape(3, 5)),
            shows(_4S, points(WEAK_4_LEVEL), shape(5, 10)),
            shows(_2C, points(MAX_PASSED), shape(5, 10)),
            shows(_2D, points(MAX_PASSED), shape(5, 10)),
            shows(_2H, points(MAX_PASSED), shape(5, 10)),
            shows(_1NT, points(6, 10), shape(SPADES, 0, 2)),
            shows(_2NT, points(11, 12), shape(SPADES, 0, 2)),
        ])
    else:
        choices.add_rules(solid_suit.bids)
        choices.add_rules(jacoby_2nt.initiate)
        game, hearts = GAME_OR_BETTER, shape(HEARTS, 0, 4)
        dummy_game = dummy_points(SPADES, game)
        choices.add_rules([
            partner_choices(rebids.responder_changed_suits),
            # A 2/1 game force comes first, even with 4 spades.
            properties([_2C, _2D, _2H], rebids.two_over_one, forcing_to_game=True),
            shows(_2C, points(game), longer_than(DIAMONDS), hearts),
            shows(_2C, points(game), shape(4), longer_or_equal_to(DIAMONDS), hearts),
            shows(_2C, dummy_game, longer_than(DIAMONDS), hearts),
            shows(_2C, dummy_game, shape(4), longer_or_equal_to(DIAMONDS), hearts),
            shows(_2D, points(game), longer_or_equal_to(CLUBS), hearts),
            shows(_2D, dummy_game, longer_or_equal_to(CLUBS), hearts),
            shows(_2H, shape(5, 10), points(game)),
            properties(raises, rebids.responder_raised_major, agree_trump=True),
            shows(_2S, dummy_points(RAISE_1), shape(3, 5)),
            shows(_3S, dummy_points(MEDIUM_HAND), shape(4, 5)),
            shows(_4S, points(WEAK_4_LEVEL), shape(5, 10)),
            properties(_1NT, rebids.semi_forcing_notrump, announce=user_text.SEMI_FORCING),
            shows(_1NT, points(RESPOND_1NT_OVER_MAJOR), shape(SPADES, 0, 3)),
            shows(_3NT, FLAT, points(RAISE_TO_3NT)),
        ])
    choices.add_rules(weak_jump_shift(SPADES))
    choices.add_pass_rule(points(RESPOND_PASS))
    return choices


def _notrump_responses_to_minor(minor):
    def response(level, point_range, factory):
        bid = Bid(level, NT)
        diamonds = shape(DIAMONDS, 0, 4) if minor == CLUBS else None
        return [
            partner_choices(bid, factory),
            shows(bid, points(point_range), shape(HEARTS, 0, 3), shape(SPADES, 0, 3), diamonds),
        ]

    rules = response(1, RESPOND_1NT_OVER_MINOR, rebids.responder_changed_suits)
    rules += response(2, RESPOND_2NT_OVER_MINOR, rebids.minor_invited_to_game)
    if minor == CLUBS:
        rules += response(3, RESPOND_3NT_OVER_CLUBS, rebids.responder_changed_suits)
    return rules


def weak_open(ps):
    """Responses to a weak opening."""
    return [
        # TODO: Artificial inquiry 2NT.
        shows(_4H, FIT_8_PLUS, RuleOf17()),
        shows(_4H, fit(10)),
        shows(_4S, FIT_8_PLUS, RuleOf17()),
        shows(_4S, fit(10)),
        shows(_3D, FIT_9_PLUS),
        shows(_3H, FIT_9_PLUS),
        shows(_3S, FIT_9_PLUS),
        shows(PASS),
    ]


# ---- With interference

def _opps_interfered(ps, open_suit):
    if ps.rho.doubled:
        return _opps_doubled(ps, open_suit)
    if ps.rho.bid.suit not in (None, open_suit):
        return _opps_overcalled_suit(ps, open_suit, ps.rho.bid.level, ps.rho.bid.suit)
    # Over no-trump or a bid in our own suit there is nothing special yet.
    return ps.pair_state.system.get_position_calls(ps)


def _opps_overcalled_suit(ps, open_suit, level, overcall_suit):
    choices = PositionCalls(ps)
    choices.add_rules(solid_suit.bids)
    choices.add_rules(doubles.initiate_negative)
    choices.add_rules(weak_jump_shift(open_suit))

    raises = new_suits = []
    # Over a higher overcall there is no room for these.
    if level <= 5:
        raises = _raises_over_overcall(ps, open_suit, level, overcall_suit)
        lower, higher = (
            ps.contract.next_available_bid(suit)
            for suit in SUITS if suit not in (open_suit, overcall_suit)
        )
        new_suits = [
            properties([lower, higher], rebids.responder_changed_suits,
                       forcing_1_round=not ps.is_passed_hand),
            *_below_slam(new_suits_over_overcall(lower, higher)),
        ]
    # One list, because properties hold for the calls of their own list only.
    choices.add_rules([
        partner_choices(rebids.responder_changed_suits),
        properties([_1NT, _2NT, _3NT], rebids.responder_bid_notrump),
        shows(_1H, points(RESPOND_1_LEVEL), shape(4), longer_or_equal_to(SPADES)),
        shows(_1H, points(RESPOND_1_LEVEL), shape(5, 11), longer_than(SPADES)),
        shows(_1S, points(RESPOND_1_LEVEL), shape(4), shape(HEARTS, 0, 3)),
        shows(_1S, points(RESPOND_1_LEVEL), shape(5, 11), longer_or_equal_to(HEARTS)),
        *raises,
        shows(_1NT, OPPS_STOPPED, points(RAISE_1)),
        shows(_2NT, OPPS_STOPPED, points(11, 12)),
        *new_suits,
        partner_choices(PASS, rebids.responder_passed_in_competition),
        # There may be points to respond but no good call, so it shows none.
        shows(PASS),
    ])
    return choices


def _below_slam(rules):
    return [rule for rule in rules if rule.call.level <= 5]


def _raises_over_overcall(ps, open_suit, level, overcall_suit):
    raise_partner = ps.contract.next_available_bid(open_suit)
    cue_raise = Bid(level + 1, overcall_suit)
    weak_raise = Bid(raise_partner.level + 1, open_suit)
    minor = open_suit in (CLUBS, DIAMONDS)
    weak_fit = FIT_8_PLUS if minor else FIT_9_PLUS
    raised = rebids.responder_raised_minor if minor else rebids.responder_raised_major
    return [
        properties([raise_partner, weak_raise], raised, trump=open_suit),
        properties(cue_raise, raised, forcing_1_round=True, trump=open_suit),
        *_below_slam([
            shows(raise_partner, FIT_8_PLUS, dummy_points(RAISE_1)),
            shows(cue_raise, fit(open_suit), dummy_points(open_suit, LIMIT_RAISE_OR_BETTER)),
            shows(weak_raise, weak_fit, dummy_points(WEAK_JUMP_RAISE)),
        ]),
    ]


def new_suits_over_overcall(lower, higher):
    """The longer of two unbid suits; with 4-4 the lower, with 5-5 the higher.

    Differs from C#, which compares the higher suit with itself and so passes with a
    longer lower suit. tools/csharp_rules.py has the C# version.
    """
    game = points(NEW_SUIT_2_LEVEL)
    return [
        shows(lower, shape(4), shape(higher.suit, 0, 4), game),
        shows(lower, shape(5, 10), longer_than(higher.suit), game),
        shows(higher, shape(5, 10), longer_or_equal_to(lower.suit), game),
        shows(higher, shape(4), shape(lower.suit, 0, 3), game),
    ]


def _opps_doubled(ps, open_suit):
    one_level = points(RESPOND_X_1_LEVEL)
    partners_suit = partner(has_shown_suit())
    choices = PositionCalls(ps)
    choices.add_rules(solid_suit.bids)
    choices.add_rules([
        properties(REDOUBLE, forcing_1_round=True),
        shows(REDOUBLE, points(RESPOND_REDOUBLE)),
        shows(_1H, one_level, shape(4), longer_or_equal_to(SPADES)),
        shows(_1H, one_level, shape(5, 11), longer_than(SPADES)),
        shows(_1S, one_level, shape(4), shape(HEARTS, 0, 3)),
        shows(_1S, one_level, shape(5, 11), longer_or_equal_to(HEARTS)),
        shows(_1D, shape(4, 11), one_level),
        # A good fit but a weak hand: jump.
        shows(Bid(3, open_suit), FIT_9_PLUS, points(RESPOND_X_JUMP)),
        shows(_2C, partners_suit, FIT_8_PLUS, one_level),
        shows(_2C, shape(5, 11), one_level),
        shows(_2D, partners_suit, FIT_8_PLUS, one_level),
        shows(_2D, IS_NON_JUMP, shape(5, 11), one_level),
        shows(_2H, partners_suit, FIT_8_PLUS, one_level),
        shows(_2H, IS_NON_JUMP, shape(5, 11), one_level),
        shows(_2S, partners_suit, FIT_8_PLUS, one_level),
        shows(_1NT, one_level),
        shows(PASS, points(RESPOND_PASS)),
    ])
    return choices
