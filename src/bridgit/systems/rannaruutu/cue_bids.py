"""Cue bids: a new suit below game, once a major is agreed and the pair is forced to game.

A cue bid shows the ace, the king, a singleton or a void. The cheapest one is bid, so a suit that
was skipped has no control. A hand asks for key cards when every side suit has a control and the
pair has the points. If partner denied a control that this hand does not have either, it bids game.
"""

from functools import partial

from bridgit.constraints import HandConstraint, ace_and_king, high_card_points
from bridgit.engine import partner_bids, shows
from bridgit.model import PASS, SUITS, Bid

from .partnership import forcing
from .slam import ASK, major_slam


class Control(HandConstraint):
    """First or second-round control of a suit."""

    def __init__(self, suit):
        self._suit = suit

    def conforms(self, call, ps, hs):
        shape, honours = hs.suits[self._suit].shape, ace_and_king(hs, self._suit)
        if shape is not None and shape[1] <= 1:
            return True
        return honours is None or honours > 0

    def describe(self, call, ps):
        return f"control in {self._suit.name.lower()}"


def interest(ps, least=0):
    """The points with which a slam is possible if partner has the most that partner can have."""
    most = (ps.partner.public_summary.high_card_points or (0, 40))[1]
    return high_card_points(max(ASK[0] - most, least), 40)


def slam_tries(ps, major, points):
    """The first cue bid, with `points`, or the key card ask at once."""
    none = frozenset()
    if not room(ps, major, none):
        return major_slam(ps, major)
    return [
        *ask(ps, major, side_suits(major)),
        *cue_bids(ps, major, none, none, points),
    ]


def side_suits(major):
    return [suit for suit in SUITS if suit is not major]


def room(ps, major, known):
    """The cue bids below game, cheapest first."""
    bids = []
    for suit in side_suits(major):
        bid = next((bid for level in (2, 3, 4)
                    if ps.is_valid_next_call(bid := Bid(level, suit))), None)
        if suit not in known and bid is not None and bid < Bid(4, major):
            bids.append(bid)
    return sorted(bids)


def ask(ps, major, needed):
    """RKCB with a control in the `needed` suits."""
    controls = [Control(suit) for suit in SUITS if suit in needed]
    return [
        shows(feature.call, *feature.constraints, *controls)
        if hasattr(feature, "constraints") else feature
        for feature in major_slam(ps, major)
    ]


def cue_bids(ps, major, known, denied, *points, above=None, reply=()):
    """`denied` are the suits where partner has no control. Only bids over `above` are used, but
    the others count as skipped. `reply` is what partner needs to show a control in return."""
    rules, skipped = [], set()
    for bid in room(ps, major, known):
        if above is not None and bid < above:
            skipped.add(bid.suit)
            continue
        now_known = known | denied | {bid.suit}
        answer = partial(_after_cue_bid, major, now_known, frozenset(skipped) - now_known,
                         reply)
        controls = [Control(suit) for suit in SUITS if suit in denied | {bid.suit}]
        rules += [
            forcing(bid, answer, to_game=True, convention="Cue bid"),
            shows(bid, *points, *controls),
        ]
        skipped.add(bid.suit)
    return rules


def _after_cue_bid(major, known, denied, reply, ps):
    game = Bid(4, major)
    # Game denies only the controls that there was room to show.
    missing = denied | {bid.suit for bid in room(ps, major, known)}
    return [
        *ask(ps, major, set(side_suits(major)) - known),
        *cue_bids(ps, major, known, denied, *reply),
        partner_bids(game, partial(after_sign_off, major, missing)),
        shows(game),
    ]


def after_sign_off(major, missing, ps):
    return [*ask(ps, major, missing), shows(PASS)]
