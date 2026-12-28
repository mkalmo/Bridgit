"""One hand's points, and the seat rules that depend on them."""

from enum import Enum

from bridgit.model import Suit

from .base import HandConstraint, call_suit, range_text

__all__ = [
    "PASS_IN_4TH_SEAT",
    "PassIn4thSeat",
    "PointType",
    "RuleOf17",
    "RuleOf9",
    "ShowsPoints",
    "dummy_points",
    "high_card_points",
    "points",
]


class PointType(Enum):
    HIGH_CARD = 1
    STARTING = 2
    DUMMY = 3


class ShowsPoints(HandConstraint):
    def __init__(self, trump, low, high, point_type):
        self._trump = trump
        self._min = low
        self._max = high
        self._type = point_type

    def conforms(self, call, ps, hs):
        points = None
        if self._type is PointType.HIGH_CARD:
            points = hs.high_card_points
        elif self._type is PointType.STARTING:
            points = hs.starting_points
        elif (suit := call_suit(self._trump, call)) is not None:
            points = hs.suits[suit].dummy_points
        if points is None:
            points = hs.points
        low, high = (0, 100) if points is None else points
        return self._min <= high and self._max >= low

    def show(self, call, ps, hs):
        if self._type is PointType.HIGH_CARD:
            hs.show_high_card_points(self._min, self._max)
        elif self._type is PointType.STARTING:
            hs.show_starting_points(self._min, self._max)
        elif (suit := call_suit(self._trump, call)) is not None:
            hs.show_dummy_points(suit, self._min, self._max)

    def describe(self, call, ps):
        text = range_text(self._min, self._max, 40)
        if self._type is PointType.HIGH_CARD:
            return f"{text} HCP"
        if self._type is PointType.STARTING:
            return f"{text} points"
        return None if call_suit(self._trump, call) is None else f"{text} dummy points"

    def describe_all(self, call, ps, constraints):
        """One text for all the point constraints of a rule."""
        best = self
        for other in constraints:
            if other._type is PointType.DUMMY or (
                other._type is PointType.HIGH_CARD and best._type is not PointType.STARTING
            ):
                best = other
        return best.describe(call, ps)


class PassIn4thSeat(HandConstraint):
    """Fourth seat passes unless high-card points plus spades reach 15."""

    def conforms(self, call, ps, hs):
        if ps.seat != 4:
            return False
        if hs.high_card_points is None:
            return True
        return hs.high_card_points[1] + hs.suits[Suit.SPADES].get_shape()[1] < 15


class RuleOf17(HandConstraint):
    def __init__(self, suit=None):
        self._suit = suit

    def conforms(self, call, ps, hs):
        suit = call_suit(self._suit, call)
        if suit is None:
            return False
        if hs.high_card_points is None:
            return True
        return hs.high_card_points[1] + hs.suits[suit].get_shape()[1] >= 17

    def describe(self, call, ps):
        return "rule of 17"


class RuleOf9(HandConstraint):
    """Whether to leave a takeout double in."""

    def conforms(self, call, ps, hs):
        if not ps.is_opponents_contract:
            return False
        bid = ps.contract.bid
        if bid is None or bid.suit is None:
            return False
        points = hs.suits[bid.suit].rule_of_9
        return points is None or bid.level + points >= 9

    def describe(self, call, ps):
        return "rule of 9"


def _points(point_type, low, high, trump=None):
    if isinstance(low, tuple):
        low, high = low
    return ShowsPoints(trump, low, high, point_type)


def high_card_points(low, high=None):
    """high_card_points(low, high) or high_card_points((low, high))."""
    return _points(PointType.HIGH_CARD, low, high)


def points(low, high=None):
    """Starting points: high cards plus length."""
    return _points(PointType.STARTING, low, high)


def dummy_points(first, second=None):
    """dummy_points(low, high), dummy_points((low, high)) or
    dummy_points(trump, (low, high))."""
    if isinstance(first, Suit) or (first is None and isinstance(second, tuple)):
        return _points(PointType.DUMMY, second, None, trump=first)
    return _points(PointType.DUMMY, first, second)


PASS_IN_4TH_SEAT = PassIn4thSeat()
