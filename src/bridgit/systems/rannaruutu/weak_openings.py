"""The bidding after our weak openings: the weak twos, 2NT and the three-level preempts.

Opener has 6-10 points. A weak two has six cards, or a good five-card suit in third seat.
"""

from functools import partial

from bridgit.constraints import (
    NOT_BALANCED,
    high_card_points,
    longer_or_equal_to,
    longer_than,
    shape,
    top_honours,
)
from bridgit.engine import partner_bids, shows
from bridgit.model import PASS, SUITS, Bid, Strain

from .fallback import MAJORS, slams
from .partnership import accepts, fit, forcing, to_play

CLUBS, DIAMONDS, HEARTS, SPADES = SUITS
NT = Strain.NOTRUMP

# Opener.
MINIMUM = high_card_points(6, 8)
MAXIMUM = high_card_points(9, 10)

# Responder.
STRONG = high_card_points(15, 40)


# Weak twos.


def weak_two(suit, ps):
    """With 15+ points responder asks with 2NT or bids a suit. Raises are to play."""
    three, ask = Bid(3, suit), Bid(2, NT)
    rules = [
        *slams(ps),
        forcing(ask, partial(_ask_answers, suit), convention="Strength ask"),
        *to_play(three),
        *_strong_suits(suit),
        shows(ask, STRONG),
    ]
    if suit.is_major:
        game = Bid(4, suit)
        rules += [
            *to_play(game),
            shows(game, high_card_points(6, 14), shape(4, 13), NOT_BALANCED),
        ]
    rules.append(shows(three, high_card_points(6, 14), shape(3, 13)))
    for major in MAJORS:
        if major > suit:
            bid = Bid(2, major)
            rules += [
                partner_bids(bid, partial(_after_two_level, major)),
                shows(bid, high_card_points(10, 14), shape(5, 13)),
            ]
    return [*rules, shows(PASS)]


def _strong_suits(suit):
    """A new suit at the three level, with no fit for opener's major."""
    rules = []
    no_fit = shape(suit, 0, 1 if suit.is_major else 13)
    for other in reversed(SUITS):
        if other is suit:
            continue
        bid = Bid(3, other)
        rules += [
            forcing(bid, partial(_after_strong_suit, suit, other)),
            shows(bid, STRONG, shape(5 if other.is_major else 6, 13), no_fit),
        ]
    return rules


def _after_two_level(major, ps):
    """2D-2H, 2D-2S or 2H-2S: 10-14 points and five cards, not forcing."""
    three = Bid(3, major)
    return [
        partner_bids(three, accepts(Bid(4, major), 13)),
        shows(three, MAXIMUM, shape(3, 13)),
        shows(PASS),
    ]


def _after_strong_suit(suit, other, ps):
    """A raise, then the opening suit with a minimum and no-trump with a maximum."""
    own, notrump = Bid(3, suit), Bid(3, NT)
    rules = [
        partner_bids(own, partial(_after_repeated_suit, suit, other)),
        partner_bids(notrump, partial(_after_3nt, other)),
    ]
    if other.is_major:
        rules += [*to_play(Bid(4, other)), shows(Bid(4, other), shape(3, 13))]
    if own > Bid(3, other):
        rules.append(shows(own, MINIMUM))
        rules.append(shows(notrump, MAXIMUM))
    else:
        rules.append(shows(notrump))
    return rules


def _after_repeated_suit(suit, other, ps):
    enough = high_card_points(17, 40)
    rules = [*slams(ps)]
    if other.is_major:
        rules.append(shows(Bid(4, other), enough, shape(6, 13)))
    return [*rules, shows(Bid(3, NT), enough), shows(PASS)]


def _after_3nt(other, ps):
    long_major = [shows(Bid(4, other), shape(6, 13))] if other.is_major else []
    return [*slams(ps), *long_major, shows(PASS)]


def _ask_answers(suit, ps):
    good, bad = top_honours(2, suit=suit), top_honours(0, 1, suit=suit)
    # The points that responder needs for game after each answer.
    answers = (
        (CLUBS, MINIMUM, bad, 17),
        (DIAMONDS, MINIMUM, good, 16),
        (HEARTS, MAXIMUM, bad, 15),
        (SPADES, MAXIMUM, good, 15),
    )
    rules = []
    for step, strength, quality, needed in answers:
        bid = Bid(3, step)
        factory = partial(_after_answer, suit, needed)
        # Over an answer in opener's own suit responder can pass.
        rules += [
            partner_bids(bid, factory) if step is suit else forcing(bid, factory),
            shows(bid, strength, quality),
        ]
    return rules


def _after_answer(suit, needed, ps):
    game, three = high_card_points(needed, 40), Bid(3, suit)
    rules = [*slams(ps), *to_play(three, Bid(3, NT))]
    if suit.is_major:
        rules += [*to_play(Bid(4, suit)), shows(Bid(4, suit), game, fit(ps, suit))]
    return [*rules, shows(Bid(3, NT), game), shows(three), shows(PASS)]


# 2NT: both minors.


def two_notrump(ps):
    """Three of a minor is to play, and three of a major is forcing."""
    clubs, diamonds, three_notrump = Bid(3, CLUBS), Bid(3, DIAMONDS), Bid(3, NT)
    rules = [
        *slams(ps),
        *to_play(clubs, diamonds, three_notrump, Bid(5, CLUBS), Bid(5, DIAMONDS)),
    ]
    for major in MAJORS:
        bid = Bid(3, major)
        rules += [
            forcing(bid, partial(_after_major, major)),
            shows(bid, high_card_points(16, 40), shape(6, 13)),
        ]
    # With length in both minors there is little in the majors, so 3NT is not safe.
    rules += [
        shows(Bid(5, DIAMONDS), high_card_points(13, 40), shape(4, 13), longer_than(CLUBS)),
        shows(Bid(5, CLUBS), high_card_points(13, 40), shape(4, 13)),
        shows(three_notrump, high_card_points(17, 40)),
        shows(diamonds, longer_than(CLUBS)),
        shows(clubs, longer_or_equal_to(DIAMONDS)),
    ]
    return rules


def _after_major(major, ps):
    return [
        *to_play(Bid(4, major), Bid(3, NT)),
        shows(Bid(4, major), shape(1, 13)),
        shows(Bid(3, NT)),
    ]


# Three-level preempts.


def preempt(suit, ps):
    """A new suit invites. Opener has seven cards, or six good clubs."""
    rules = [*slams(ps)]
    if suit.is_major:
        game = Bid(4, suit)
        rules += [
            *to_play(game),
            shows(game, high_card_points(10, 40), shape(3, 13)),
            shows(game, high_card_points(15, 40), shape(1, 2)),
        ]
    for other in reversed(SUITS):
        if other is suit:
            continue
        if other.is_major:
            game = Bid(4, other)
            rules += [
                *to_play(game),
                shows(game, high_card_points(18, 40), shape(6, 13)),
                shows(game, high_card_points(15, 40), shape(7, 13)),
            ]
        if other > suit:
            bid = Bid(3, other)
            rules += [
                partner_bids(bid, partial(_after_invitation, other)),
                shows(bid, high_card_points(14, 17), shape(6, 13)),
            ]
    three_notrump = Bid(3, NT)
    rules += to_play(three_notrump)
    if not suit.is_major:
        # With an honour opposite, the suit should run.
        rules += [
            shows(three_notrump, high_card_points(16, 40), shape(suit, 2, 13),
                  top_honours(1, suit=suit)),
            *to_play(Bid(5, suit)),
            shows(Bid(5, suit), high_card_points(14, 40), shape(4, 13), NOT_BALANCED),
        ]
    return [*rules, shows(three_notrump, high_card_points(18, 40)), shows(PASS)]


def _after_invitation(suit, ps):
    """Responder has 14-17 points and six cards."""
    three_notrump = Bid(3, NT)
    if not suit.is_major:
        return [*to_play(three_notrump), shows(three_notrump, MAXIMUM), shows(PASS)]
    game = Bid(4, suit)
    return [
        *to_play(game, three_notrump),
        shows(game, shape(2, 13)),
        shows(three_notrump, MAXIMUM),
        shows(PASS),
    ]
