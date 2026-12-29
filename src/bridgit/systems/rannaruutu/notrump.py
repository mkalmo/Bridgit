"""The bidding after our 1NT opening: 15-17 points, balanced, no five-card major.

It is also used after a 1NT overcall, which can have 18 points.
"""

from functools import partial

from bridgit.constraints import (
    NOT_BALANCED,
    HandConstraint,
    ace_and_king,
    call_suit,
    high_card_points,
    longer,
    shape,
    top_honours,
)
from bridgit.engine import partner_bids, shows
from bridgit.model import PASS, SUITS, Bid, Strain

from .fallback import slams
from .partnership import accepts, forcing, to_play
from .slam import gerber

CLUBS, DIAMONDS, HEARTS, SPADES = SUITS
NT = Strain.NOTRUMP

# Opener.
MINIMUM = high_card_points(15, 15)
MAXIMUM = high_card_points(16, 18)
ACCEPT = 16
ACCEPT_SLAM = high_card_points(17, 18)

# Responder.
WEAK = high_card_points(0, 7)
INVITE = high_card_points(8, 9)
INVITE_OR_BETTER = high_card_points(8, 40)
GAME = high_card_points(10, 15)
GAME_OR_BETTER = high_card_points(10, 40)
INVITE_SLAM = high_card_points(16, 17)
SLAM = high_card_points(18, 40)


class _LittleOutside(HandConstraint):
    """At most a queen outside the suit of the bid.

    A summary does not say where the jacks are, so one jack too many gets through.
    """

    def conforms(self, call, ps, hs):
        suit = call_suit(None, call)
        inside, have_queen = ace_and_king(hs, suit), hs.suits[suit].have_queen
        if None in (hs.high_card_points, hs.count_kings, inside, have_queen):
            return True
        aces, kings = min(hs.count_aces), min(hs.count_kings)
        if aces + kings > inside:
            return False
        queens_and_jacks = hs.high_card_points[0] - 4 * aces - 3 * kings
        return queens_and_jacks - 2 * have_queen <= 3

    def describe(self, call, ps):
        return "at most a queen outside"


def responses(ps):
    two_notrump, three_notrump = Bid(2, NT), Bid(3, NT)
    rules = [
        forcing(Bid(2, CLUBS), _stayman_answers, convention="Stayman"),
        forcing(Bid(2, DIAMONDS), partial(_complete, HEARTS),
                   convention="Transfer to hearts"),
        forcing(Bid(2, HEARTS), partial(_complete, SPADES), convention="Transfer to spades"),
        forcing(Bid(2, SPADES), _minor_answers, convention="Transfer to the minors"),
        partner_bids(two_notrump, accepts(three_notrump, ACCEPT)),
        partner_bids(Bid(4, NT), _slam_answers),
    ]
    for suit in SUITS:
        jump = Bid(3, suit)
        rules += [
            partner_bids(jump, partial(_after_good_suit, suit)),
            shows(jump, high_card_points(5, 9), shape(6, 13), top_honours(2), _LittleOutside()),
        ]
    rules += [
        *gerber(),
        # With two five-card majors the spades come first.
        shows(Bid(2, DIAMONDS), shape(HEARTS, 5, 13), longer(HEARTS, SPADES)),
        shows(Bid(2, HEARTS), shape(SPADES, 5, 13)),
        shows(Bid(2, CLUBS), INVITE_OR_BETTER, shape(HEARTS, 4)),
        shows(Bid(2, CLUBS), INVITE_OR_BETTER, shape(SPADES, 4)),
        shows(Bid(2, SPADES), high_card_points(0, 9), shape(CLUBS, 6, 13)),
        shows(Bid(2, SPADES), high_card_points(0, 9), shape(DIAMONDS, 6, 13)),
        shows(Bid(2, SPADES), WEAK, shape(CLUBS, 5), shape(DIAMONDS, 5)),
        shows(PASS, WEAK),
    ]
    return rules + _notrump_by_strength()


def _notrump_by_strength():
    return [
        shows(Bid(2, NT), INVITE),
        shows(Bid(3, NT), GAME),
        shows(Bid(4, NT), INVITE_SLAM),
        shows(Bid(6, NT), SLAM),
    ]


def _slam_answers(ps):
    """After the quantitative 4NT."""
    return [shows(Bid(6, NT), ACCEPT_SLAM), shows(PASS)]


def _after_good_suit(suit, ps):
    if suit.is_major:
        game = Bid(4, suit)
        return [
            shows(game, shape(3, 5)),
            shows(game, high_card_points(17, 18)),
            shows(PASS),
        ]
    # With an honour opposite, the suit should run.
    return [shows(Bid(3, NT), top_honours(1, suit=suit)), shows(PASS)]


# Stayman.


def _stayman_answers(ps):
    two_diamonds, two_hearts, two_spades = (Bid(2, s) for s in SUITS[1:])
    rules = [
        partner_bids(two_diamonds, _after_no_major),
        partner_bids(two_hearts, partial(_after_major, HEARTS)),
        partner_bids(two_spades, partial(_after_major, SPADES)),
        shows(two_hearts, shape(4)),
        shows(two_spades, shape(4), shape(HEARTS, 2, 3)),
    ]
    for minor in (CLUBS, DIAMONDS):
        rules += [
            partner_bids(Bid(3, minor), _after_maximum_with_minor),
            shows(Bid(3, minor), MAXIMUM, shape(5), shape(HEARTS, 2, 3), shape(SPADES, 2, 3)),
        ]
    rules.append(shows(two_diamonds, shape(HEARTS, 2, 3), shape(SPADES, 2, 3)))
    return rules


def _after_no_major(ps):
    return [
        partner_bids(Bid(2, NT), accepts(Bid(3, NT), ACCEPT)),
        partner_bids(Bid(4, NT), _slam_answers),
        *_notrump_by_strength(),
    ]


def _after_major(major, ps):
    rules = [
        partner_bids(Bid(3, major), accepts(Bid(4, major), ACCEPT)),
        shows(Bid(3, major), INVITE, shape(4, 13)),
        shows(Bid(4, major), high_card_points(10, 17), shape(4, 13)),
        shows(Bid(6, major), SLAM, shape(4, 13)),
    ]
    if major is SPADES:
        return rules + _after_no_major(ps)
    # Responder has four spades, or there would be no Stayman. Opener can have them too.
    four_spades = shape(SPADES, 4)
    return [
        *rules,
        partner_bids(Bid(2, NT), lambda ps: [
            shows(Bid(4, SPADES), MAXIMUM, four_spades),
            shows(Bid(3, SPADES), MINIMUM, four_spades),
            shows(Bid(3, NT), MAXIMUM),
            shows(PASS),
        ]),
        partner_bids(Bid(3, NT), lambda ps: [shows(Bid(4, SPADES), four_spades), shows(PASS)]),
        partner_bids(Bid(4, NT), lambda ps: [
            shows(Bid(6, SPADES), ACCEPT_SLAM, four_spades),
            shows(Bid(6, NT), ACCEPT_SLAM),
            shows(PASS),
        ]),
        *(shows(rule.call, *rule.constraints, four_spades) for rule in _notrump_by_strength()),
    ]


def _after_maximum_with_minor(ps):
    return slams(ps) + [shows(Bid(3, NT), INVITE_OR_BETTER)]


# Transfers to the majors.


def _complete(major, ps):
    bid = Bid(2, major)
    return [partner_bids(bid, partial(_after_transfer, major)), shows(bid)]


def _after_transfer(major, ps):
    five, six = shape(major, 5), shape(major, 6, 13)
    invite, game = Bid(3, major), Bid(4, major)
    rules = [
        partner_bids(invite, accepts(game, ACCEPT)),
        partner_bids(Bid(2, NT), partial(_after_transfer_and_2nt, major)),
        partner_bids(Bid(3, NT), lambda ps: [shows(game, shape(3, 4)), shows(PASS)]),
        partner_bids(Bid(4, NT), lambda ps: [
            shows(Bid(6, major), ACCEPT_SLAM, shape(3, 4)),
            shows(Bid(6, NT), ACCEPT_SLAM),
            shows(PASS),
        ]),
        shows(PASS, WEAK),
    ]
    if major is HEARTS:
        two_spades = Bid(2, SPADES)
        rules += [
            forcing(two_spades, _after_both_majors),
            shows(two_spades, INVITE_OR_BETTER, five, shape(4, 5)),
        ]
        others = (CLUBS, DIAMONDS)
    else:
        others = (HEARTS, CLUBS, DIAMONDS)
    for suit in others:
        bid = Bid(3, suit)
        rules += [
            forcing(bid, partial(_after_second_suit, major, suit), to_game=True),
            shows(bid, GAME_OR_BETTER, five, shape(4, 8), NOT_BALANCED),
        ]
    return [
        *rules,
        shows(invite, INVITE, six),
        shows(game, high_card_points(10, 17), six),
        shows(Bid(6, major), SLAM, six),
        *_notrump_by_strength(),
    ]


def _after_transfer_and_2nt(major, ps):
    support = shape(major, 3, 4)
    return [
        shows(Bid(4, major), MAXIMUM, support),
        shows(Bid(3, major), MINIMUM, support),
        shows(Bid(3, NT), MAXIMUM),
        shows(PASS),
    ]


def _after_both_majors(ps):
    """Responder has five hearts, four or more spades and 8+ points."""
    rules = []
    for major, support in ((SPADES, shape(SPADES, 4)), (HEARTS, shape(HEARTS, 3, 4))):
        rules += [
            partner_bids(Bid(3, major), partial(_on_to_game, Bid(4, major))),
            shows(Bid(4, major), MAXIMUM, support),
            shows(Bid(3, major), MINIMUM, support),
        ]
    return rules + [
        partner_bids(Bid(2, NT), partial(_on_to_game, Bid(3, NT))),
        shows(Bid(3, NT), MAXIMUM),
        shows(Bid(2, NT), MINIMUM),
    ]


def _on_to_game(game, ps):
    return slams(ps) + [shows(game, GAME_OR_BETTER), shows(PASS, INVITE)]


def _after_second_suit(major, suit, ps):
    rules = [shows(Bid(4, major), shape(3, 4))]
    if suit is HEARTS:
        rules.insert(0, shows(Bid(4, HEARTS), shape(4)))
    return rules + [shows(Bid(3, NT))]


# 2S, the transfer to the minors.


def _minor_answers(ps):
    return [
        partner_bids(Bid(2, NT), _after_minimum),
        partner_bids(Bid(3, CLUBS), _after_maximum),
        shows(Bid(2, NT), MINIMUM),
        shows(Bid(3, CLUBS), MAXIMUM),
    ]


def _after_minimum(ps):
    three_clubs, three_diamonds = Bid(3, CLUBS), Bid(3, DIAMONDS)
    return [
        *to_play(three_clubs, three_diamonds),
        shows(PASS, INVITE),
        shows(three_diamonds, WEAK, shape(6, 13), longer(DIAMONDS, CLUBS)),
        shows(three_clubs, WEAK, shape(5, 13)),
    ]


def _after_maximum(ps):
    three_diamonds = Bid(3, DIAMONDS)
    return [
        *to_play(three_diamonds),
        shows(Bid(3, NT), INVITE),
        shows(three_diamonds, WEAK, shape(6, 13), longer(DIAMONDS, CLUBS)),
        shows(PASS, WEAK, shape(CLUBS, 5, 13)),
    ]
