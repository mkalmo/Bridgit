"""What the two hands of a side have together: fit and points."""

from bridgit.model import Suit

from .auction_facts import has_shown_suit, is_jump, partner
from .base import ConstraintGroup, HandConstraint, call_suit, range_text

__all__ = [
    "FIT_8_PLUS",
    "FIT_9_PLUS",
    "PairShowsMinShape",
    "PairShowsPoints",
    "fit",
    "pair_points",
    "raise_partner",
]


class PairShowsMinShape(HandConstraint):
    """At least `minimum` cards in a suit between the two hands (or not)."""

    def __init__(self, suit, minimum, desired=True):
        self._suit = suit
        self._min = minimum
        self._desired = desired

    def conforms(self, call, ps, hs):
        suit = call_suit(self._suit, call)
        if suit is None:
            return False
        most = hs.suits[suit].get_shape()[1]
        partners = ps.partner.public_summary.suits[suit].get_shape()[0]
        return (most + partners >= self._min) == self._desired

    def show(self, call, ps, hs):
        if (suit := call_suit(self._suit, call)) is None:
            return
        low, high = ps.public_summary.suits[suit].get_shape()
        needed = self._min - ps.partner.public_summary.suits[suit].get_shape()[0]
        if needed > low:
            hs.show_shape(suit, needed, max(needed, high))

    def describe(self, call, ps):
        suit = call_suit(self._suit, call)
        return None if suit is None else f"{self._min}+ pair {suit.symbol}"


class PairShowsPoints(HandConstraint):
    """The pair's points are in a range, counted for the suit if one was shown."""

    def __init__(self, suit, low, high):
        self._suit = suit
        self._min = low
        self._max = high

    def _points(self, call, ps, hs):
        points = hs.starting_points
        if (suit := call_suit(self._suit, call)) is not None:
            first = ps.pair_state.first_to_show(suit)
            if first is ps:
                points = hs.suits[suit].long_hand_points
            elif first is not None:
                points = hs.suits[suit].dummy_points
        if points is None:
            points = hs.points
            # Suit points can be a good deal higher than starting points.
            if points is not None:
                points = points[0], points[1] + 8
        return (0, 100) if points is None else points

    def conforms(self, call, ps, hs):
        low, high = self._points(call, ps, hs)
        partners = self._points(call, ps.partner, ps.partner.public_summary)[0]
        return high + partners >= self._min and low + partners <= self._max

    def show(self, call, ps, hs):
        partners = self._points(call, ps.partner, ps.partner.public_summary)[0]
        low = max(self._min - partners, 0)
        high = max(self._max - partners, 0)
        suit = call_suit(self._suit, call)
        first = None if suit is None else ps.pair_state.first_to_show(suit)
        if first is None:
            hs.show_starting_points(low, high)
        elif first is ps:
            hs.show_long_hand_points(suit, low, high)
        else:
            hs.show_dummy_points(suit, low, high)

    def describe(self, call, ps):
        return f"{range_text(self._min, self._max, 40)} pair points"


def fit(count=8, suit=None, desired=True):
    """fit(count, suit, desired), or fit(suit, desired) for an 8-card fit."""
    if isinstance(count, Suit):
        count, suit, desired = 8, count, True if suit is None else suit
    return PairShowsMinShape(suit, count, desired)


def pair_points(first, second=None):
    """pair_points(low, high), pair_points((low, high)) or
    pair_points(suit, (low, high))."""
    suit = None
    if isinstance(first, Suit) or (first is None and isinstance(second, tuple)):
        suit, (low, high) = first, second
    elif isinstance(first, tuple):
        low, high = first
    else:
        low, high = first, second
    return PairShowsPoints(suit, low, high)


def raise_partner(suit=None, jump=0, cards=8):
    return ConstraintGroup(partner(has_shown_suit(suit)), fit(cards, suit), is_jump(jump))


FIT_8_PLUS = fit(8)
FIT_9_PLUS = fit(9)
