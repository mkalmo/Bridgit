"""The bidding after 1M-2NT, which agreed the major with 11 or more points.

The next bids show controls, the cheapest first. A cue bid below three of the major promises no extra
strength, and helps to decide on game as well as slam. Three of the major is "nothing more", and
can be passed. A minimum does not show a control above it, unless it has said that it is one.
"""

from functools import partial

from bridgit.constraints import high_card_points
from bridgit.engine import partner_bids, shows
from bridgit.model import PASS, SUITS, Bid

from .cue_bids import Control, after_sign_off, ask, cue_bids, interest, room, side_suits
from .partnership import forcing

# Opener.
MINIMUM = high_card_points(10, 13)
MAXIMUM = high_card_points(14, 16)

# Responder. With 11-12 there is a game if every side suit has a control.
GAME = high_card_points(13, 40)

NONE = frozenset()


def opener(major, ps):
    three = Bid(3, major)
    return [
        *_controls_below_three(ps, major, NONE, NONE, _responder),
        partner_bids(three, partial(_after_opener_stops, major, NONE)),
        shows(three, MINIMUM),
        *cue_bids(ps, major, NONE, NONE, MAXIMUM, above=three),
        *_game(major, NONE, MAXIMUM),
    ]


def _responder(major, known, denied, ps):
    """Opener has shown a control, with any strength."""
    three = Bid(3, major)
    return [
        *ask(ps, major, _open_suits(major, known)),
        *_controls_below_three(ps, major, known, denied, _opener_again),
        *cue_bids(ps, major, known, denied, interest(ps), above=three, reply=[MAXIMUM]),
        *_games(major, known),
        partner_bids(three, partial(_after_responder_stops, major)),
        shows(three),
    ]


def _opener_again(major, known, denied, ps):
    """Both have shown a control. One more below three of the major is free, also with a minimum."""
    three = Bid(3, major)
    return [
        *_controls_below_three(ps, major, known, denied, _all_controlled),
        partner_bids(three, partial(_after_opener_stops, major, known)),
        shows(three, MINIMUM),
        *cue_bids(ps, major, known, denied, MAXIMUM, above=three),
        *_game(major, known, MAXIMUM),
    ]


def _all_controlled(major, known, _denied, ps):
    """1S-2NT-3C-3D-3H."""
    return [*ask(ps, major, _open_suits(major, known)), *_game(major, known)]


def _after_opener_stops(major, known, ps):
    return [
        *ask(ps, major, _open_suits(major, known)),
        *cue_bids(ps, major, known, NONE, interest(ps), above=Bid(3, major)),
        *_games(major, known),
        shows(PASS),
    ]


def _after_responder_stops(major, ps):
    """Responder has 11-12 points, and a side suit may be open."""
    return [shows(Bid(4, major), MAXIMUM), shows(PASS)]


def _controls_below_three(ps, major, known, denied, answer):
    """A cue bid that leaves room to stop. `denied` are the suits where partner has no control."""
    rules, skipped = [], set()
    for bid in room(ps, major, known):
        if bid > Bid(3, major):
            break
        now_known = known | denied | {bid.suit}
        rules += [
            forcing(bid, partial(answer, major, now_known, frozenset(skipped) - now_known),
                    convention="Cue bid"),
            shows(bid, *_controls(denied | {bid.suit})),
        ]
        skipped.add(bid.suit)
    return rules


def _games(major, known):
    """Game by responder: on points, or with a control in every suit."""
    return [
        *_game(major, known, GAME),
        shows(Bid(4, major), *_controls(_open_suits(major, known))),
    ]


def _game(major, known, *constraints):
    four = Bid(4, major)
    return [
        partner_bids(four, partial(after_sign_off, major, _open_suits(major, known))),
        shows(four, *constraints),
    ]


def _open_suits(major, known):
    return set(side_suits(major)) - known


def _controls(suits):
    return [Control(suit) for suit in SUITS if suit in suits]
