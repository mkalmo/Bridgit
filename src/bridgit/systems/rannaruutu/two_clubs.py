"""The bidding after our 2C opening: 11-16 points and six clubs, or five and a four-card major."""

from functools import partial

from bridgit.constraints import (
    BALANCED,
    high_card_points,
    longer_or_equal_to,
    longer_than,
    longest_major,
    shape,
)
from bridgit.engine import partner_bids, shows
from bridgit.model import PASS, SUITS, Bid, Strain

from .fallback import MAJORS, slams
from .game_force import choose_notrump, game_force
from .partnership import accepts, forcing

CLUBS, DIAMONDS, HEARTS, SPADES = SUITS
NT = Strain.NOTRUMP

# Opener.
MINIMUM = high_card_points(11, 13)
MAXIMUM = high_card_points(14, 16)
ACCEPT = 13

# Responder.
WEAK = high_card_points(6, 10)
INVITE = high_card_points(11, 12)
INVITE_OR_BETTER = high_card_points(11, 40)
GAME = high_card_points(13, 40)


def responses(ps):
    relay, two_notrump, three_clubs = Bid(2, DIAMONDS), Bid(2, NT), Bid(3, CLUBS)
    three_spades, three_hearts = Bid(3, SPADES), Bid(3, HEARTS)
    rules = [
        forcing(relay, _relay_answers, convention="Relay"),
        partner_bids(two_notrump, accepts(Bid(3, NT), ACCEPT)),
        partner_bids(three_clubs, accepts(Bid(3, NT), 15)),
        *(partner_bids(Bid(2, major), partial(_after_weak_major, major)) for major in MAJORS),
        *(forcing(Bid(3, suit), game_force, to_game=True) for suit in SUITS[1:]),
    ]
    # Six cards are enough with an invitation.
    for points, length in ((GAME, 5), (INVITE, 6)):
        rules += [
            shows(three_spades, points, shape(length, 13), longer_or_equal_to(HEARTS)),
            shows(three_hearts, points, shape(length, 13), longer_than(SPADES)),
        ]
    return [
        *rules,
        shows(Bid(3, DIAMONDS), GAME, shape(6, 13), longest_major(3)),
        shows(two_notrump, INVITE, BALANCED, longest_major(3)),
        shows(relay, INVITE_OR_BETTER),
        shows(Bid(2, SPADES), WEAK, shape(5, 13), longer_or_equal_to(HEARTS)),
        shows(Bid(2, HEARTS), WEAK, shape(5, 13), longer_than(SPADES)),
        shows(three_clubs, high_card_points(8, 10), shape(3, 13)),
        shows(PASS),
    ]


def _after_weak_major(major, ps):
    """Responder has 6-10 points and five cards."""
    three, four, clubs = Bid(3, major), Bid(4, major), Bid(3, CLUBS)
    return [
        partner_bids(three, accepts(four, 9)),
        partner_bids(clubs, lambda ps: [shows(PASS)]),
        shows(four, MAXIMUM, shape(4, 13)),
        shows(three, MAXIMUM, shape(3)),
        shows(clubs, shape(6, 13), shape(major, 0, 1)),
        shows(PASS),
    ]


def _relay_answers(ps):
    two_notrump, three_clubs = Bid(2, NT), Bid(3, CLUBS)
    rules = [
        # Opposite a maximum there is always enough for game.
        forcing(two_notrump, game_force, to_game=True),
        partner_bids(three_clubs, _after_minimum),
    ]
    for suit in (HEARTS, SPADES, DIAMONDS):
        bid = Bid(3, suit)
        rules += [
            forcing(bid, game_force, to_game=True),
            shows(bid, MAXIMUM, shape(CLUBS, 6, 13), shape(4, 13)),
        ]
    return [
        *rules,
        *(partner_bids(Bid(2, major), partial(_after_major, major)) for major in MAJORS),
        shows(Bid(2, HEARTS), shape(4)),
        shows(Bid(2, SPADES), shape(4), shape(HEARTS, 0, 3)),
        shows(two_notrump, MAXIMUM, longest_major(3)),
        shows(three_clubs, MINIMUM, longest_major(3)),
    ]


def _after_minimum(ps):
    """2C-2D-3C: opener has 11-13 points, six clubs and no major."""
    return [*slams(ps), *choose_notrump(ps, None, GAME, ACCEPT), shows(PASS)]


def _after_major(major, ps):
    """2C-2D-2H or 2C-2D-2S: four cards and 11-16 points."""
    support = shape(major, 4, 13)
    three, four, clubs = Bid(3, major), Bid(4, major), Bid(3, CLUBS)
    return [
        *slams(ps),
        partner_bids(three, accepts(four, ACCEPT)),
        partner_bids(clubs, accepts(Bid(3, NT), 14)),
        shows(four, GAME, support),
        shows(three, INVITE, support),
        shows(clubs, INVITE, shape(4, 13)),
        *choose_notrump(ps, INVITE, GAME, ACCEPT),
    ]
