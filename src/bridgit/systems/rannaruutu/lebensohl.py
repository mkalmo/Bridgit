"""Lebensohl: over their suit at the two level, 2NT tells partner to bid 3C.

It is used when partner opened 1NT and the next hand overcalled in diamonds or a major, and
when partner doubled a weak two. After 3C a suit lower than theirs is to play and a higher one
invites. With game values their suit and 3NT show four cards in another major, without and with
a stopper; bid directly they deny it.
"""

from functools import partial

from bridgit.constraints import OPPS_STOPPED, high_card_points, shape
from bridgit.engine import partner_bids, shows
from bridgit.model import DOUBLE, PASS, SUITS, Bid, Strain

from .fallback import MAJORS
from .game_force import game_force
from .partnership import accepts, forcing, to_play

CLUBS = SUITS[0]
NT = Strain.NOTRUMP
RELAY = Bid(2, NT)


def after_1nt(theirs, ps):
    """Partner has 15-17 points. A double is for penalty, and a direct new major is forcing."""
    weak, invite, game = high_card_points(0, 7), high_card_points(8, 9), high_card_points(10, 40)
    higher = [suit for suit in SUITS if suit > theirs]
    rules = [
        *to_play(DOUBLE, *(Bid(2, suit) for suit in higher)),
        _relay(theirs, invite, game, accept=16, length=5),
    ]
    for major in _other_majors(theirs):
        bid = Bid(3, major)
        rules += [
            forcing(bid, partial(_after_five_card_major, major), to_game=True),
            shows(bid, game, shape(5, 13)),
        ]
    rules.append(shows(DOUBLE, high_card_points(8, 40), shape(theirs, 4, 13)))
    rules += _game_hands(theirs, game)
    rules += [shows(RELAY, invite, shape(suit, 5, 13)) for suit in higher]
    for length in range(13, 4, -1):
        for suit in reversed(SUITS):
            if suit > theirs:
                rules.append(shows(Bid(2, suit), weak, shape(length)))
            elif suit < theirs:
                rules.append(shows(RELAY, high_card_points(0, 9), shape(suit, length)))
    return [*rules, shows(PASS, high_card_points(0, 9))]


def after_double(theirs, rebid, ps):
    """Partner doubled a weak two and goes on with `rebid`. There is a bid for every hand."""
    weak, invite, game = high_card_points(0, 8), high_card_points(9, 11), high_card_points(12, 40)
    majors = _other_majors(theirs)
    others = [suit for suit in reversed(SUITS) if suit is not theirs]
    rules = [
        partner_bids(rebid),
        *to_play(Bid(3, NT), *(Bid(4, major) for major in majors)),
        _relay(theirs, invite, game, accept=14, length=4),
        *(shows(Bid(4, major), game, shape(5, 13)) for major in majors),
        *_game_hands(theirs, game),
        *(shows(Bid(3, suit), invite, shape(5, 13)) for suit in others),
        *(shows(RELAY, invite, shape(suit, 4)) for suit in others if suit > theirs),
        *(shows(Bid(3, suit), invite) for suit in others if suit < theirs),
    ]
    for length in range(13, 3, -1):
        for suit in others:
            if suit > theirs:
                rules.append(shows(Bid(2, suit), weak, shape(length)))
            else:
                rules.append(shows(RELAY, weak, shape(suit, length)))
    return [*rules, shows(RELAY, weak)]


def _other_majors(theirs):
    return [major for major in MAJORS if major is not theirs]


def _game_hands(theirs, game):
    cue, three_notrump = Bid(3, theirs), Bid(3, NT)
    return [
        forcing(cue, game_force, to_game=True),
        *(shows(RELAY, game, shape(major, 4)) for major in _other_majors(theirs)),
        shows(three_notrump, game, OPPS_STOPPED),
        shows(cue, game),
    ]


def _relay(theirs, invite, game, accept, length):
    three_clubs = Bid(3, CLUBS)
    after = partial(_after_relay, theirs, invite, game, accept, length)
    return forcing(RELAY, lambda ps: [partner_bids(three_clubs, after), shows(three_clubs)],
                   convention="Lebensohl")


def _after_relay(theirs, invite, game, accept, length, ps):
    cue, three_notrump = Bid(3, theirs), Bid(3, NT)
    majors = _other_majors(theirs)
    rules = [
        partner_bids(three_notrump, partial(_after_slow_3nt, majors)),
        forcing(cue, partial(_after_slow_cue, majors), to_game=True),
        shows(three_notrump, game, OPPS_STOPPED),
        shows(cue, game),
    ]
    for suit in SUITS:
        bid = Bid(3, suit)
        if suit > theirs:
            rules += [
                partner_bids(bid, accepts(Bid(4, suit), accept)),
                shows(bid, invite, shape(length, 13)),
            ]
        elif suit < theirs:
            rules += to_play(bid)
    lower = [suit for suit in reversed(SUITS) if suit < theirs]
    for count in range(13, 0, -1):
        rules += [
            shows(PASS if suit is CLUBS else Bid(3, suit), shape(suit, count)) for suit in lower
        ]
    return rules


def _after_slow_3nt(majors, ps):
    if len(majors) > 1:
        return [shows(PASS)]
    return [shows(Bid(4, majors[0]), shape(4, 13)), shows(PASS)]


def _after_slow_cue(majors, ps):
    if len(majors) == 1:
        return [shows(Bid(4, majors[0]), shape(4, 13)), shows(Bid(3, NT))]
    rules = []
    for major in reversed(majors):
        bid = Bid(3, major)
        rules += [
            forcing(bid, partial(_four_opposite_four, major)), shows(bid, shape(4, 13)),
        ]
    return [*rules, shows(Bid(3, NT))]


def _four_opposite_four(major, ps):
    return [shows(Bid(4, major), shape(4, 13)), shows(Bid(3, NT))]


def _after_five_card_major(major, ps):
    return [shows(Bid(4, major), shape(3, 13)), shows(Bid(3, NT))]
