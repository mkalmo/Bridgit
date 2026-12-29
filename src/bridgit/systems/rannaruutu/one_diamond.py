"""The bidding after our 1D opening.

Opener has 11-16 points (10 in third seat), no five-card major and no six clubs, and is either
balanced with at most 14 points or not balanced. The bid says nothing about diamonds.
"""

from functools import partial

from bridgit.constraints import (
    BALANCED,
    NOT_BALANCED,
    high_card_points,
    longer,
    longer_or_equal_to,
    longer_than,
    longest_major,
    shape,
)
from bridgit.engine import partner_bids, shows
from bridgit.model import PASS, SUITS, Bid, Strain

from .fallback import slams
from .game_force import choose_notrump, game_force
from .partnership import accepts, forcing, to_play

CLUBS, DIAMONDS, HEARTS, SPADES = SUITS
NT = Strain.NOTRUMP

# Opener. A reverse or a jump promises a maximum.
MINIMUM = high_card_points(10, 13)
MAXIMUM = high_card_points(14, 16)
TOP = high_card_points(16, 16)
ACCEPT = 13
# Opposite an invitation.
REFUSES = high_card_points(10, ACCEPT - 1)
ACCEPTS = high_card_points(ACCEPT, 16)

# Responder.
WEAK = high_card_points(6, 10)
INVITE = high_card_points(11, 12)
INVITE_OR_BETTER = high_card_points(11, 40)
GAME = high_card_points(13, 40)
JUMP = high_card_points(17, 40)
SUIT_WEAK = high_card_points(6, 9)
SUIT_INVITE = high_card_points(10, 12)
# Opposite a maximum.
GAME_OPPOSITE_MAXIMUM = high_card_points(9, 40)


def responses(ps):
    """A four-card major comes before everything but a strong jump in a five-card major."""
    one_notrump, two_notrump, three_notrump = (Bid(level, NT) for level in (1, 2, 3))
    hearts, spades = Bid(1, HEARTS), Bid(1, SPADES)
    major_jumps = [Bid(2, SPADES), Bid(2, HEARTS)]
    minor_jumps = [Bid(3, DIAMONDS), Bid(3, CLUBS)]
    rules = [
        *(forcing(bid, game_force, to_game=True) for bid in major_jumps + minor_jumps),
        forcing(hearts, partial(_after_major, HEARTS)),
        forcing(spades, partial(_after_major, SPADES)),
        *(forcing(Bid(2, minor), partial(_after_minor, minor)) for minor in (CLUBS, DIAMONDS)),
        partner_bids(one_notrump, _after_1nt),
        partner_bids(two_notrump, _after_2nt),
        *to_play(three_notrump),
        shows(Bid(2, SPADES), JUMP, shape(5, 13), longer_or_equal_to(HEARTS)),
        shows(Bid(2, HEARTS), JUMP, shape(5, 13), longer_than(SPADES)),
        shows(spades, high_card_points(6, 40), shape(5, 13), longer_or_equal_to(HEARTS)),
        shows(hearts, high_card_points(6, 40), shape(4, 13)),
        shows(spades, high_card_points(6, 40), shape(4, 13)),
    ]
    # From here on there is no four-card major.
    no_major = longest_major(3)
    for length in range(13, 4, -1):
        rules += [
            shows(bid, JUMP, shape(length), NOT_BALANCED, no_major) for bid in minor_jumps
        ]
    rules += [
        shows(three_notrump, high_card_points(13, 15), BALANCED, no_major),
        shows(two_notrump, INVITE, BALANCED, no_major),
    ]
    # What is left: 11-16 points not balanced, or 16+ balanced.
    for length in range(13, 3, -1):
        minors = (CLUBS, DIAMONDS) if length == 4 else (DIAMONDS, CLUBS)
        rules += [
            shows(Bid(2, minor), INVITE_OR_BETTER, shape(length), no_major)
            for minor in minors
        ]
    return [
        *rules,
        shows(one_notrump, WEAK, no_major),
        shows(PASS, high_card_points(0, 5)),
    ]


# 1D-1H and 1D-1S.


def _after_major(major, ps):
    two, three = Bid(2, major), Bid(3, major)
    one_notrump = Bid(1, NT)
    rules = [
        partner_bids(two, partial(_after_raise, major)),
        partner_bids(three, lambda ps: [
            *slams(ps), shows(Bid(4, major), GAME_OPPOSITE_MAXIMUM), shows(PASS),
        ]),
        partner_bids(one_notrump, partial(_after_1nt_rebid, major)),
        shows(three, MAXIMUM, shape(4)),
        shows(two, MINIMUM, shape(4)),
    ]
    if major is HEARTS:
        one_spade = Bid(1, SPADES)
        rules += [partner_bids(one_spade, _after_one_spade_rebid), shows(one_spade, shape(4))]
    else:
        reverse = Bid(2, HEARTS)
        rules += [
            partner_bids(reverse, _after_reverse),
            shows(reverse, MAXIMUM, NOT_BALANCED, shape(4)),
        ]
    return [
        *rules,
        shows(one_notrump, high_card_points(10, 14), BALANCED, shape(major, 2, 3)),
        *_minor_rebids(partial(_after_minor_rebid, major), partial(_after_diamond_jump, major)),
    ]


def _minor_rebids(after_two, after_jump):
    """Unbalanced hands without a major to show. 2C has diamonds too."""
    clubs, diamonds, jump = Bid(2, CLUBS), Bid(2, DIAMONDS), Bid(3, DIAMONDS)
    return [
        partner_bids(clubs, partial(after_two, CLUBS)),
        partner_bids(diamonds, partial(after_two, DIAMONDS)),
        partner_bids(jump, after_jump),
        shows(jump, MAXIMUM, shape(6, 13)),
        shows(diamonds, MINIMUM, shape(6, 13)),
        shows(clubs, NOT_BALANCED, shape(4, 5), shape(DIAMONDS, 4, 5)),
        shows(diamonds, NOT_BALANCED, shape(5)),
    ]


def _after_raise(major, ps):
    three, four = Bid(3, major), Bid(4, major)
    return [
        *slams(ps),
        partner_bids(three, accepts(four, ACCEPT)),
        shows(four, GAME),
        shows(three, INVITE),
        shows(PASS),
    ]


def _own_suit(major):
    """Responder's six cards."""
    two, three, four = (Bid(level, major) for level in (2, 3, 4))
    return [
        *to_play(two),
        partner_bids(three, accepts(four, ACCEPT)),
        shows(four, GAME, shape(6, 13)),
        shows(three, SUIT_INVITE, shape(6, 13)),
        shows(two, SUIT_WEAK, shape(6, 13)),
    ]


def _after_1nt_rebid(major, ps):
    """Opener has 10-14 points, balanced."""
    return [
        *slams(ps),
        *_checkback(major),
        *_own_suit(major),
        *choose_notrump(ps, INVITE, GAME, ACCEPT),
        shows(PASS),
    ]


def _after_one_spade_rebid(ps):
    """1D-1H-1S: opener has four spades, at most three hearts and 10-16 points."""
    support = shape(SPADES, 4, 13)
    two, three, four = (Bid(level, SPADES) for level in (2, 3, 4))
    one_notrump = Bid(1, NT)
    return [
        *slams(ps),
        partner_bids(two, lambda ps: [
            partner_bids(three, accepts(four, 9)),
            shows(three, high_card_points(15, 16)),
            shows(PASS),
        ]),
        partner_bids(three, accepts(four, ACCEPT)),
        shows(four, GAME, support),
        shows(three, INVITE, support),
        shows(two, WEAK, support),
        *_checkback(HEARTS),
        *_own_suit(HEARTS),
        *choose_notrump(ps, INVITE, GAME, ACCEPT),
        partner_bids(one_notrump, _after_1nt),
        shows(one_notrump, WEAK),
    ]


def _checkback(major):
    bid = Bid(2, CLUBS)
    return [
        forcing(bid, partial(_checkback_answers, major), convention="Checkback"),
        shows(bid, INVITE_OR_BETTER, shape(major, 5)),
    ]


def _checkback_answers(major, ps):
    """Responder has 11-16 points and five cards, so a maximum is enough for game."""
    three, fewer = shape(major, 3), shape(major, 0, 2)
    other = SPADES if major is HEARTS else HEARTS
    no_support, same, maximum, notrump = (
        Bid(2, strain) for strain in (DIAMONDS, major, other, NT)
    )
    return [
        forcing(no_support, lambda ps: [
            *to_play(Bid(2, NT)), shows(Bid(3, NT), GAME), shows(Bid(2, NT), INVITE),
        ]),
        partner_bids(same, accepts(Bid(4, major), 13)),
        forcing(maximum, lambda ps: [*to_play(Bid(4, major)), shows(Bid(4, major))]),
        forcing(notrump, lambda ps: [*to_play(Bid(3, NT)), shows(Bid(3, NT))]),
        shows(no_support, REFUSES, fewer),
        shows(same, REFUSES, three),
        shows(maximum, ACCEPTS, three),
        shows(notrump, ACCEPTS, fewer),
    ]


def _after_reverse(ps):
    """1D-1S-2H: opener has four hearts and 14-16 points."""
    two_spades, two_notrump, three_hearts = Bid(2, SPADES), Bid(2, NT), Bid(3, HEARTS)
    support = shape(HEARTS, 4, 13)
    return [
        *slams(ps),
        *to_play(two_spades, two_notrump, three_hearts),
        shows(Bid(4, HEARTS), GAME_OPPOSITE_MAXIMUM, support),
        shows(Bid(4, SPADES), GAME_OPPOSITE_MAXIMUM, shape(6, 13)),
        shows(Bid(3, NT), GAME_OPPOSITE_MAXIMUM),
        shows(three_hearts, support),
        shows(two_spades, shape(5, 13)),
        shows(two_notrump),
    ]


def _after_diamond_jump(major, ps):
    """Opener has six diamonds and 14-16 points."""
    return [
        *slams(ps),
        shows(Bid(4, major), GAME_OPPOSITE_MAXIMUM, shape(6, 13)),
        shows(Bid(3, NT), GAME_OPPOSITE_MAXIMUM),
        shows(PASS),
    ]


def _after_minor_rebid(major, minor, ps):
    """Opener bid 2C or 2D. The other major is artificial: 11-16 points and five cards in
    responder's own."""
    artificial = Bid(2, SPADES if major is HEARTS else HEARTS)
    two, raise_ = Bid(2, major), Bid(3, minor)
    rules = [
        *slams(ps),
        forcing(artificial, partial(_after_artificial_major, major)),
        partner_bids(raise_, accepts(Bid(3, NT), 14)),
        *_own_suit(major),
        shows(artificial, INVITE_OR_BETTER, shape(major, 5)),
        shows(raise_, SUIT_INVITE, NOT_BALANCED, shape(4, 13)),
        *choose_notrump(ps, INVITE, GAME, ACCEPT),
    ]
    if minor is CLUBS:
        rules += _diamond_preference()
    return [
        *rules,
        shows(two, WEAK, shape(5), shape(minor, 0, 2)),
        shows(PASS),
    ]


def _diamond_preference():
    """Opener's 2C showed diamonds too."""
    bid = Bid(2, DIAMONDS)
    return [*to_play(bid), shows(bid, WEAK, shape(3, 13), longer(DIAMONDS, CLUBS))]


def _after_artificial_major(major, ps):
    support = shape(major, 3)
    cheapest = next(bid for level in (2, 3) if ps.is_valid_next_call(bid := Bid(level, major)))
    return [
        *to_play(Bid(4, major), Bid(3, NT)),
        partner_bids(cheapest, accepts(Bid(4, major), 13)),
        partner_bids(Bid(2, NT), accepts(Bid(3, NT), 13)),
        shows(Bid(4, major), ACCEPTS, support),
        shows(cheapest, REFUSES, support),
        shows(Bid(3, NT), ACCEPTS),
        shows(Bid(2, NT), REFUSES),
    ]


# No-trump responses.


def _after_1nt(ps):
    """1D-1NT and 1D-1H-1S-1NT: 6-10 points."""
    two_notrump = Bid(2, NT)
    return [
        partner_bids(two_notrump, accepts(Bid(3, NT), 9)),
        shows(two_notrump, TOP, shape(DIAMONDS, 0, 5)),
        *_minor_rebids(_after_1nt_and_minor, accepts(Bid(3, NT), 9)),
        shows(PASS),
    ]


def _after_1nt_and_minor(minor, ps):
    raise_ = Bid(3, minor)
    return [
        partner_bids(raise_, accepts(Bid(3, NT), 15)),
        shows(raise_, high_card_points(9, 10), shape(4, 13)),
        *(_diamond_preference() if minor is CLUBS else []),
        shows(PASS),
    ]


def _after_2nt(ps):
    """1D-2NT: 11-12 points, balanced."""
    three_diamonds = Bid(3, DIAMONDS)
    return [
        *to_play(three_diamonds),
        shows(Bid(3, NT), ACCEPTS),
        shows(three_diamonds, REFUSES, shape(6, 13)),
        shows(PASS),
    ]


# 1D-2C and 1D-2D: 11-16 points and five cards, or 16+ and balanced.


def _after_minor(minor, ps):
    raise_, two_notrump, three_notrump = Bid(3, minor), Bid(2, NT), Bid(3, NT)
    rules = [
        partner_bids(raise_, partial(_after_minor_answer, minor)),
        partner_bids(two_notrump, partial(_after_minor_answer, minor)),
        partner_bids(three_notrump, partial(_after_minor_answer, minor)),
        shows(three_notrump, ACCEPTS),
        shows(raise_, REFUSES, NOT_BALANCED, shape(4, 13)),
    ]
    if minor is CLUBS:
        two_diamonds = Bid(2, DIAMONDS)
        rules += [
            partner_bids(two_diamonds, partial(_after_minor_answer, minor)),
            shows(two_diamonds, REFUSES, NOT_BALANCED, shape(5, 13)),
        ]
    return [*rules, shows(two_notrump, REFUSES)]


def _after_minor_answer(minor, ps):
    """Also after 3NT, where only a slam is left to bid."""
    if ps.contract.bid == Bid(3, NT):
        return game_force(ps)
    three = Bid(3, minor)
    rules = [
        *slams(ps),
        *choose_notrump(ps, None, GAME, ACCEPT),
        *to_play(three),
        shows(three, INVITE, shape(6, 13)),
    ]
    if ps.contract.bid == Bid(2, DIAMONDS):
        two_notrump = Bid(2, NT)
        rules += [*to_play(two_notrump), shows(two_notrump, INVITE, shape(DIAMONDS, 0, 1))]
    return [*rules, shows(PASS)]
