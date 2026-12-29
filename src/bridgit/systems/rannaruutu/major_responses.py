"""The responses to 1H and 1S, and the bidding after a raise.

Opener has 11-16 points (10 in third seat) and five or more cards.
"""

from functools import partial

from bridgit.constraints import NOT_BALANCED, high_card_points, shape
from bridgit.engine import partner_bids, shows
from bridgit.model import PASS, SUITS, Bid, Strain

from . import drury, major_rebids
from .cue_bids import interest, slam_tries
from .fallback import slams
from .partnership import accepts, forcing, to_play

CLUBS, DIAMONDS, HEARTS, SPADES = SUITS
NT = Strain.NOTRUMP

# Opener.
MINIMUM = high_card_points(10, 13)
MAXIMUM = high_card_points(14, 16)

# Responder.
WEAK = high_card_points(0, 5)
SIMPLE = high_card_points(6, 10)
INVITE_OR_BETTER = high_card_points(11, 40)


def one_heart(ps):
    one_spade = Bid(1, SPADES)
    return [
        *_raises(ps, HEARTS),
        *_strong_jumps(HEARTS),
        forcing(one_spade, major_rebids.after_one_spade),
        # Any other bid without support denies four spades.
        shows(one_spade, high_card_points(6, 40), shape(4, 13)),
        *_two_level(HEARTS, _natural_minors(ps)),
        *_one_notrump(HEARTS),
    ]


def one_spade(ps):
    two_hearts = Bid(2, HEARTS)
    return [
        *_raises(ps, SPADES),
        *_strong_jumps(SPADES),
        forcing(two_hearts, partial(major_rebids.after_two_level, SPADES, HEARTS)),
        shows(two_hearts, INVITE_OR_BETTER, shape(5, 13)),
        *_two_level(SPADES, _natural_minors(ps)),
        *_one_notrump(SPADES),
    ]


def _natural_minors(ps):
    """Opposite a third-seat opening 2C is Drury."""
    return (DIAMONDS,) if ps.partner.seat == 3 else (CLUBS, DIAMONDS)


def _others(major):
    return [suit for suit in SUITS if suit is not major]


def _cheapest_jump(major, suit):
    """The single jump in the suit over one of the major."""
    return Bid(2 if suit > major else 3, suit)


def _splinter(major, suit):
    return Bid(3 if suit > major else 4, suit)


def _raises(ps, major):
    two, three, two_notrump = Bid(2, major), Bid(3, major), Bid(2, NT)
    rules = [
        partner_bids(two, partial(_after_raise, major)),
        *to_play(three),
        forcing(two_notrump, partial(_after_2nt, major), trump=major),
    ]
    for suit in _others(major):
        bid = _splinter(major, suit)
        rules += [
            forcing(bid, lambda ps: [shows(Bid(4, major))],
                       to_game=True, trump=major, convention="Splinter"),
            shows(bid, high_card_points(11, 15), shape(major, 4, 13), shape(0, 1)),
        ]
    if ps.partner.seat == 3:
        # A passed hand has at most 10 points.
        rules += drury.ask(major, high_card_points(9, 10), good=14)
    return rules + [
        shows(two_notrump, INVITE_OR_BETTER, shape(major, 3, 13)),
        shows(three, high_card_points(3, 6), shape(4, 13), NOT_BALANCED),
        shows(two, SIMPLE, shape(3, 13)),
    ]


def _strong_jumps(major):
    rules = []
    for suit in reversed(_others(major)):
        bid = _cheapest_jump(major, suit)
        rules += [
            forcing(bid, partial(_after_strong_jump, major, suit), to_game=True),
            shows(bid, high_card_points(15, 40), shape(6, 13)),
        ]
    return rules


def _two_level(major, minors):
    """The longer minor; of two five-card suits diamonds, of two four-card suits clubs."""
    rules = [
        forcing(Bid(2, suit), partial(major_rebids.after_two_level, major, suit))
        for suit in minors
    ]
    for length in range(13, 3, -1):
        for suit in minors if length == 4 else reversed(minors):
            rules.append(shows(Bid(2, suit), INVITE_OR_BETTER, shape(length)))
    return rules


def _one_notrump(major):
    bid = Bid(1, NT)
    return [
        partner_bids(bid, partial(major_rebids.after_one_notrump, major)),
        shows(bid, SIMPLE),
        shows(PASS, WEAK),
    ]


def _after_raise(major, ps):
    three = Bid(3, major)
    return [
        partner_bids(three, accepts(Bid(4, major), 9)),
        shows(three, high_card_points(15, 16)),
        shows(PASS),
    ]


def _after_2nt(major, ps):
    three, four = Bid(3, major), Bid(4, major)
    rules = [
        partner_bids(three, partial(_after_minimum, major)),
        shows(three, MINIMUM),
    ]
    for suit in _others(major):
        bid = _splinter(major, suit)
        rules += [
            forcing(bid, partial(_after_maximum, major, (suit,)), to_game=True,
                    convention="Autosplinter"),
            shows(bid, MAXIMUM, shape(major, 6, 13), shape(0, 1)),
        ]
    # Over 1H, 3S is the autosplinter, so opener can not show spades.
    for suit in _others(major):
        if suit < major:
            bid = Bid(3, suit)
            rules += [
                forcing(bid, partial(_after_maximum, major, ()), to_game=True),
                shows(bid, MAXIMUM, shape(4, 8)),
            ]
    return [*rules, shows(four, MAXIMUM)]


def _after_minimum(major, ps):
    return [
        *slam_tries(ps, major, interest(ps)),
        shows(Bid(4, major), high_card_points(13, 40)),
        shows(PASS),
    ]


def _after_maximum(major, controls, ps):
    return [*slam_tries(ps, major, interest(ps), controls), shows(Bid(4, major))]


def _after_strong_jump(major, suit, ps):
    """Responder has 15+ points and six cards."""
    rules = []
    if suit.is_major:
        rules.append(shows(Bid(4, suit), shape(2, 13)))
    own = Bid(3, major)
    return rules + [
        forcing(own, partial(_after_own_suit, major, suit)), shows(own, shape(6, 13)),
        shows(Bid(3, NT)),
    ]


def _after_own_suit(major, suit, ps):
    return [*slams(ps), shows(Bid(4, major), shape(2, 13)), shows(Bid(3, NT))]
