"""The bidding after 1H or 1S and a response that is not a raise or a strong jump."""

from functools import partial

from bridgit.constraints import BALANCED, IS_NON_JUMP, high_card_points, shape
from bridgit.engine import partner_bids, shows
from bridgit.model import PASS, SUITS, Bid, Strain

from .fallback import slams
from .partnership import accepts, forcing, to_play

CLUBS, DIAMONDS, HEARTS, SPADES = SUITS
NT = Strain.NOTRUMP

# Opener. A reverse or a jump promises a maximum.
MINIMUM = high_card_points(10, 13)
MAXIMUM = high_card_points(14, 16)
TOP = high_card_points(16, 16)
ACCEPT = 13

# Responder.
WEAK = high_card_points(6, 10)
INVITE = high_card_points(11, 12)
INVITE_OR_BETTER = high_card_points(11, 40)
GAME = high_card_points(13, 40)
# With a six-card suit of their own.
SUIT_WEAK = high_card_points(6, 9)
SUIT_INVITE = high_card_points(10, 12)
# Opposite a maximum.
GAME_OPPOSITE_MAXIMUM = high_card_points(9, 40)


# 1NT, 6-10 points.


def after_one_notrump(major, ps):
    two, three, two_notrump = Bid(2, major), Bid(3, major), Bid(2, NT)
    rules = [
        *to_play(two),
        partner_bids(three, partial(_after_jump_rebid, major)),
        partner_bids(two_notrump, accepts(Bid(3, NT), 9)),
        shows(three, MAXIMUM, shape(6, 13)),
        shows(two, MINIMUM, shape(6, 13)),
        shows(two_notrump, TOP, BALANCED),
    ]
    if major is HEARTS:
        reverse = Bid(2, SPADES)
        rules += [
            partner_bids(reverse, _after_reverse),
            shows(reverse, MAXIMUM, shape(4, 6)),
        ]
    rules += _second_suits(major, partial(_preference, major))
    return [*rules, shows(PASS)]


def _second_suits(major, factory):
    """Two of a lower suit, the longest first."""
    suits = [suit for suit in reversed(SUITS) if suit < major]
    rules = [
        partner_bids(Bid(2, suit), partial(factory, suit))
        for suit in suits
    ]
    for low, high in ((5, 8), (4, 4)):
        rules += [shows(Bid(2, suit), shape(low, high)) for suit in suits]
    return rules


def _after_jump_rebid(major, ps):
    """Opener has six cards and 14-16 points."""
    return [
        shows(Bid(4, major), GAME_OPPOSITE_MAXIMUM, shape(2, 13)),
        shows(Bid(3, NT), GAME_OPPOSITE_MAXIMUM),
        shows(PASS),
    ]


def _after_reverse(ps):
    """1H-1NT-2S."""
    return [
        shows(Bid(3, NT), high_card_points(9, 10)),
        *to_play(Bid(3, HEARTS), Bid(2, NT)),
        shows(Bid(3, HEARTS), shape(2)),
        shows(Bid(2, NT)),
    ]


def _preference(major, suit, ps):
    """Opener showed a second suit over 1NT."""
    rules = [
        partner_bids(Bid(3, suit), accepts(Bid(4, suit) if suit.is_major else Bid(3, NT), 15)),
        *to_play(Bid(2, major)),
        shows(Bid(3, suit), high_card_points(9, 10), shape(4, 13)),
    ]
    if major is SPADES and suit is not HEARTS:
        rules += [
            *to_play(Bid(2, HEARTS)),
            shows(Bid(2, HEARTS), shape(6, 13)),
            shows(Bid(2, HEARTS), shape(5), shape(SPADES, 0, 1)),
        ]
    return [
        *rules,
        shows(Bid(2, major), shape(2), shape(suit, 0, 3)),
        shows(PASS),
    ]


# 1H-1S.


def after_one_spade(ps):
    one_notrump, two_notrump = Bid(1, NT), Bid(2, NT)
    two_hearts, three_hearts = Bid(2, HEARTS), Bid(3, HEARTS)
    two_spades, three_spades = Bid(2, SPADES), Bid(3, SPADES)
    return [
        partner_bids(two_spades, _after_spade_raise),
        partner_bids(three_spades, lambda ps: [
            *slams(ps), shows(Bid(4, SPADES), GAME_OPPOSITE_MAXIMUM), shows(PASS),
        ]),
        partner_bids(two_hearts, _after_heart_rebid),
        partner_bids(three_hearts, _after_heart_jump),
        partner_bids(one_notrump, _after_1nt_rebid),
        partner_bids(two_notrump, _after_2nt_rebid),
        shows(three_spades, MAXIMUM, shape(4, 8)),
        shows(two_spades, MINIMUM, shape(4, 8)),
        shows(three_hearts, MAXIMUM, shape(6, 13)),
        shows(two_hearts, MINIMUM, shape(6, 13)),
        shows(two_notrump, TOP, BALANCED, shape(SPADES, 2, 3)),
        shows(one_notrump, high_card_points(10, 15), BALANCED, shape(SPADES, 2, 3)),
        *_second_suits(HEARTS, _after_second_suit),
    ]


def _after_spade_raise(ps):
    three, four = Bid(3, SPADES), Bid(4, SPADES)
    return [
        *slams(ps),
        partner_bids(three, accepts(four, ACCEPT)),
        shows(four, GAME),
        shows(three, INVITE),
        shows(PASS),
    ]


def _own_spades():
    """Responder's six-card suit opposite a hand that has not supported it."""
    two, three, four = (Bid(level, SPADES) for level in (2, 3, 4))
    six = shape(6, 13)
    return [
        *to_play(two),
        partner_bids(three, accepts(four, ACCEPT)),
        shows(four, GAME, six),
        shows(three, SUIT_INVITE, six),
        shows(two, SUIT_WEAK, six),
    ]


def _notrump_by_strength():
    return [
        partner_bids(Bid(2, NT), accepts(Bid(3, NT), ACCEPT)),
        shows(Bid(3, NT), GAME),
        shows(Bid(2, NT), INVITE),
    ]


def _after_heart_rebid(ps):
    three, four = Bid(3, HEARTS), Bid(4, HEARTS)
    return [
        *slams(ps),
        partner_bids(three, accepts(four, ACCEPT)),
        shows(four, GAME, shape(2)),
        shows(three, INVITE, shape(2)),
        *_own_spades(),
        *_notrump_by_strength(),
        shows(PASS),
    ]


def _after_heart_jump(ps):
    return [
        *slams(ps),
        shows(Bid(4, HEARTS), GAME_OPPOSITE_MAXIMUM, shape(2)),
        shows(Bid(4, SPADES), GAME_OPPOSITE_MAXIMUM, shape(6, 13)),
        shows(Bid(3, NT), GAME_OPPOSITE_MAXIMUM),
        shows(PASS),
    ]


def _after_2nt_rebid(ps):
    return [
        *slams(ps),
        shows(Bid(4, SPADES), GAME_OPPOSITE_MAXIMUM, shape(6, 13)),
        shows(Bid(3, NT), GAME_OPPOSITE_MAXIMUM),
        shows(PASS),
    ]


def _after_1nt_rebid(ps):
    checkback = Bid(2, CLUBS)
    return [
        *slams(ps),
        forcing(checkback, _checkback_answers, convention="Checkback"),
        shows(checkback, INVITE_OR_BETTER, shape(SPADES, 5)),
        *_own_spades(),
        *_notrump_by_strength(),
        shows(PASS),
    ]


def _checkback_answers(ps):
    three, two = shape(SPADES, 3), shape(SPADES, 2)
    answers = {suit: Bid(2, suit) for suit in (DIAMONDS, HEARTS, SPADES, NT)}
    return [
        partner_bids(answers[DIAMONDS], lambda ps: [
            *slams(ps),
            *to_play(Bid(2, NT)),
            shows(Bid(3, NT), GAME),
            shows(Bid(2, NT), INVITE),
        ]),
        partner_bids(answers[HEARTS], lambda ps: [
            *slams(ps),
            *to_play(Bid(2, SPADES)),
            shows(Bid(4, SPADES), GAME),
            shows(Bid(2, SPADES), INVITE),
        ]),
        partner_bids(answers[SPADES], lambda ps: [*slams(ps), shows(Bid(4, SPADES))]),
        partner_bids(answers[NT], lambda ps: [*slams(ps), shows(Bid(3, NT))]),
        shows(answers[DIAMONDS], MINIMUM, two),
        shows(answers[HEARTS], MINIMUM, three),
        shows(answers[SPADES], MAXIMUM, three),
        shows(answers[NT], MAXIMUM, two),
    ]


def _after_second_suit(minor, ps):
    """1H-1S-2C or 1H-1S-2D, 11-16 points."""
    fourth = Bid(2, DIAMONDS) if minor is CLUBS else Bid(3, CLUBS)
    two_hearts, raise_ = Bid(2, HEARTS), Bid(3, minor)
    return [
        *slams(ps),
        *to_play(two_hearts),
        forcing(fourth, _fourth_suit_answers, to_game=True, convention="Fourth suit"),
        partner_bids(raise_, accepts(Bid(3, NT), 14)),
        shows(fourth, GAME, shape(SPADES, 5)),
        *_own_spades(),
        shows(Bid(3, NT), GAME),
        shows(raise_, SUIT_INVITE, shape(4, 13)),
        *_notrump_by_strength(),
        shows(two_hearts, WEAK, shape(2)),
        shows(PASS),
    ]


def _fourth_suit_answers(ps):
    """Responder has five spades and the points for game."""
    rules = []
    for level in (2, 3):
        spades, notrump = Bid(level, SPADES), Bid(level, NT)
        rules += [
            forcing(spades, lambda ps: [*slams(ps), shows(Bid(4, SPADES))]),
            shows(spades, IS_NON_JUMP, shape(3)),
        ]
        if level == 2:
            rules.append(forcing(notrump, lambda ps: [*slams(ps), shows(Bid(3, NT))]))
        rules.append(shows(notrump, IS_NON_JUMP, shape(SPADES, 0, 2)))
    return rules


# A new suit at the two level: 11+ points, forcing for one round.


def after_two_level(major, suit, ps):
    two, three = Bid(2, major), Bid(3, major)
    two_notrump, three_notrump = Bid(2, NT), Bid(3, NT)
    after_two = partial(_after_minimum_rebid, major, suit)
    rules = [
        partner_bids(two, after_two),
        partner_bids(two_notrump, after_two),
        forcing(three, partial(_after_major_jump, major)),
    ]
    if suit is HEARTS:
        rules += [
            partner_bids(Bid(3, HEARTS), lambda ps: [
                *slams(ps), shows(Bid(4, HEARTS), high_card_points(12, 40)), shows(PASS),
            ]),
            shows(Bid(4, HEARTS), MAXIMUM, shape(3, 8)),
            shows(Bid(3, HEARTS), MINIMUM, shape(3, 8)),
        ]
    rules += [
        shows(three, MAXIMUM, shape(6, 13)),
        shows(two, MINIMUM, shape(6, 13)),
    ]
    for other in SUITS:
        if other in (major, suit):
            continue
        bid = Bid(2 if other > suit else 3, other)
        if bid < two:
            rules += [
                partner_bids(bid, partial(_after_new_suit, major, suit, other)),
                shows(bid, shape(4, 8)),
            ]
        else:
            rules += [
                forcing(bid, lambda ps: [*slams(ps), shows(Bid(3, NT))], to_game=True),
                shows(bid, MAXIMUM, shape(4, 8)),
            ]
    rules += [
        shows(three_notrump, MAXIMUM, BALANCED),
        shows(two_notrump, MINIMUM, BALANCED),
    ]
    if not suit.is_major:
        rules += [
            partner_bids(Bid(3, suit), lambda ps: [
                *slams(ps), shows(three_notrump, GAME), shows(PASS),
            ]),
            shows(Bid(3, suit), MINIMUM, shape(4, 8)),
        ]
    # What is left has nothing better to say.
    return [*rules, shows(three_notrump, MAXIMUM), shows(two, MINIMUM)]


def _responders_notrump(major):
    """2NT and 3NT, over which opener can still have a sixth card to show."""
    six = shape(major, 6, 13)
    return [
        partner_bids(Bid(2, NT), lambda ps: [
            shows(Bid(3, major), high_card_points(10, 12), six),
            shows(Bid(4, major), six),
            shows(Bid(3, NT), high_card_points(ACCEPT, 16)),
            shows(PASS),
        ]),
        partner_bids(Bid(3, NT), lambda ps: [shows(Bid(4, major), six), shows(PASS)]),
        shows(Bid(3, NT), GAME),
        shows(Bid(2, NT), INVITE),
    ]


def _own_suit(suit):
    """Responder's six-card suit: three is an invitation."""
    six = shape(suit, 6, 13)
    three, four = Bid(3, suit), Bid(4, suit)
    invite = shows(three, INVITE, six)
    if not suit.is_major:
        return [partner_bids(three, accepts(Bid(3, NT), 14)), invite]
    return [
        partner_bids(three, lambda ps: [
            shows(four, high_card_points(ACCEPT, 16), shape(2, 13)), shows(PASS),
        ]),
        invite,
        shows(four, GAME, six),
    ]


def _after_minimum_rebid(major, suit, ps):
    """Opener bid two of the major or 2NT, with a minimum."""
    return [
        *slams(ps),
        *_own_suit(suit),
        shows(PASS, INVITE, shape(major, 2)),
        *_responders_notrump(major),
        shows(PASS),
    ]


def _after_major_jump(major, ps):
    return [*slams(ps), shows(Bid(4, major), shape(2, 13)), shows(Bid(3, NT))]


def _after_new_suit(major, suit, other, ps):
    """Opener's second suit at the two level, 11-16 points."""
    raise_ = Bid(3, other)
    rules = [*slams(ps)]
    if other.is_major:
        rules += [
            partner_bids(raise_, accepts(Bid(4, other), ACCEPT)),
            shows(Bid(4, other), GAME, shape(4, 13)),
        ]
    else:
        rules.append(partner_bids(raise_, accepts(Bid(3, NT), ACCEPT)))
    return [
        *rules,
        shows(raise_, INVITE, shape(4, 13)),
        *_own_suit(suit),
        *_responders_notrump(major),
    ]
