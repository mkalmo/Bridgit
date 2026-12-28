"""Suit lengths and how suits compare with each other."""

from bridgit.model import SUITS, Suit

from .auction_facts import IS_NOT_CUE_BID
from .base import ConstraintGroup, HandConstraint, call_suit, range_text

__all__ = [
    "BALANCED",
    "FLAT",
    "LONGEST_SUIT",
    "NOT_BALANCED",
    "NOT_FLAT",
    "REVERSE_SHAPE",
    "HasReverseShape",
    "ShowsBalanced",
    "ShowsBetterSuit",
    "ShowsFlat",
    "ShowsLongestSuit",
    "ShowsShape",
    "TakeoutSuit",
    "better",
    "better_or_equal",
    "better_or_equal_to",
    "better_than",
    "longer",
    "longer_or_equal_to",
    "longer_than",
    "longest_major",
    "shape",
    "takeout_suit",
]


class ShowsShape(HandConstraint):
    def __init__(self, suit, low, high):
        self._suit = suit
        self._min = low
        self._max = high

    def conforms(self, call, ps, hs):
        suit = call_suit(self._suit, call)
        if suit is None:
            return False
        low, high = hs.suits[suit].get_shape()
        return high >= self._min and low <= self._max

    def show(self, call, ps, hs):
        if (suit := call_suit(self._suit, call)) is not None:
            hs.show_shape(suit, self._min, self._max)

    def describe(self, call, ps):
        if (suit := call_suit(self._suit, call)) is None:
            return None
        return f"{range_text(self._min, self._max, 10)} {suit.symbol}"


class ShowsBalanced(HandConstraint):
    def __init__(self, desired):
        self._desired = desired

    def conforms(self, call, ps, hs):
        return hs.is_balanced is None or hs.is_balanced == self._desired

    def show(self, call, ps, hs):
        hs.show_balanced(self._desired)
        if self._desired:
            for suit in SUITS:
                hs.show_shape(suit, 2, 5)

    def describe(self, call, ps):
        return "balanced" if self._desired else "not balanced"


class ShowsFlat(HandConstraint):
    def __init__(self, desired=True):
        self._desired = desired

    def conforms(self, call, ps, hs):
        return hs.is_flat is None or hs.is_flat == self._desired

    def show(self, call, ps, hs):
        # C# quirk: shows "balanced" (or not), never "flat".
        hs.show_balanced(self._desired)
        if self._desired:
            for suit in SUITS:
                hs.show_shape(suit, 3, 4)

    def describe(self, call, ps):
        return "flat" if self._desired else "not flat"


class ShowsBetterSuit(HandConstraint):
    """Suit `better` is at least as good as `worse`. None means the call's suit.

    `default` is the suit preferred when the two are equal. With length_only,
    quality does not break ties in length.
    """

    def __init__(self, better, worse, default=None, length_only=False):
        self._better = better
        self._worse = worse
        self._default = default
        self._length_only = length_only

    def _suits(self, call):
        return (call_suit(s, call) for s in (self._better, self._worse, self._default))

    def conforms(self, call, ps, hs):
        better, worse, default = self._suits(call)
        if better is None or worse is None or default is None:
            return False
        better_shape = hs.suits[better].get_shape()
        worse_shape = hs.suits[worse].get_shape()
        if better_shape[1] < worse_shape[0]:
            return False
        if better_shape[1] == worse_shape[0] and worse == default:
            return False
        if not self._length_only and better_shape == worse_shape:
            return hs.suits[better].get_quality()[0] >= hs.suits[worse].get_quality()[0]
        return True

    def show(self, call, ps, hs):
        better, worse, _ = self._suits(call)
        if better is None or worse is None:
            return
        public = ps.public_summary.suits
        if public[better].shape is None:
            return
        low, high = public[worse].get_shape()
        hs.show_shape(worse, low, min(high, public[better].shape[1]))

    def describe(self, call, ps):
        better, worse, default = self._suits(call)
        if better is None or worse is None or default is None:
            return None
        verb = "longer" if self._length_only else "better"
        relation = f"{verb} or equal to" if default == better else f"{verb} than"
        return f"{better.symbol} {relation} {worse.symbol}"


class ShowsLongestSuit(HandConstraint):
    # C# quirk: this wants the minimum to beat every other maximum, which public
    # information almost never gives, so the rule is pruned and shows nothing.
    def __init__(self, suit=None):
        self._suit = suit

    def conforms(self, call, ps, hs):
        suit = call_suit(self._suit, call)
        if suit is None:
            return False
        longest_other = max(hs.suits[s].get_shape()[1] for s in SUITS if s != suit)
        return hs.suits[suit].get_shape()[0] > longest_other

    def show(self, call, ps, hs):
        if (suit := call_suit(self._suit, call)) is None:
            return
        public = ps.public_summary.suits
        # The longest suit must be longer than 3.
        shortest = max(3, *(public[s].get_shape()[0] for s in SUITS if s != suit))
        hs.show_shape(suit, shortest + 1, public[suit].get_shape()[1])

    def describe(self, call, ps):
        suit = call_suit(self._suit, call)
        return None if suit is None else f"longest suit is {suit.symbol}"


class HasReverseShape(HandConstraint):
    def conforms(self, call, ps, hs):
        if not ps.is_reverse(call):
            return False
        opening = ps.opening_bid
        opened = None if opening is None else opening.suit
        suit = call_suit(None, call)
        if opened is None or suit is None:
            return False
        low, high = hs.suits[suit].get_shape()
        return high > 3 and low < hs.suits[opened].get_shape()[1]


class TakeoutSuit(HandConstraint):
    """The best of the suits the opponents have not shown."""

    def __init__(self, suit=None):
        self._suit = suit

    def conforms(self, call, ps, hs):
        suit = call_suit(self._suit, call)
        if suit is None or ps.opps_pair_state.have_shown_suit(suit):
            return False
        return all(
            # All else being equal the higher-ranking suit is preferred.
            ShowsBetterSuit(suit, other, max(suit, other)).conforms(call, ps, hs)
            for other in SUITS
            if other != suit and not ps.opps_pair_state.have_shown_suit(other)
        )

    def show(self, call, ps, hs):
        if (suit := call_suit(self._suit, call)) is not None:
            hs.show_shape(suit, 4, 11)


def shape(first, second=None, third=None):
    """shape(count), shape(low, high), shape(suit, count) or shape(suit, low, high)."""
    suit = None
    if isinstance(first, Suit):
        suit, first, second = first, second, third
    return ShowsShape(suit, first, first if second is None else second)


def better(better_suit, worse):
    return ShowsBetterSuit(better_suit, worse, worse)


def better_or_equal(better_suit, worse):
    return ShowsBetterSuit(better_suit, worse, better_suit)


def better_than(worse):
    return ShowsBetterSuit(None, worse, worse)


def better_or_equal_to(worse):
    return ShowsBetterSuit(None, worse)


def longer(longer_suit, shorter):
    return ShowsBetterSuit(longer_suit, shorter, shorter, length_only=True)


def longer_than(shorter):
    return ShowsBetterSuit(None, shorter, shorter, length_only=True)


def longer_or_equal_to(shorter):
    return ShowsBetterSuit(None, shorter, length_only=True)


def longest_major(high):
    return ConstraintGroup(shape(Suit.HEARTS, 0, high), shape(Suit.SPADES, 0, high))


def takeout_suit(suit=None):
    return ConstraintGroup(TakeoutSuit(suit), IS_NOT_CUE_BID)


BALANCED = ShowsBalanced(True)
NOT_BALANCED = ShowsBalanced(False)
FLAT = ShowsFlat(True)
NOT_FLAT = ShowsFlat(False)
LONGEST_SUIT = ShowsLongestSuit()
REVERSE_SHAPE = HasReverseShape()
