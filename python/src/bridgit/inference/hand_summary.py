"""What is known about a hand: ranges and facts rather than cards."""

from copy import copy
from dataclasses import dataclass, field, fields
from enum import IntEnum

from bridgit.model import SUITS

from .ranges import CombineRule, combine_range, combine_set, combine_value

SHOW = CombineRule.SHOW
UNKNOWN_SHAPE = (0, 13)


class SuitQuality(IntEnum):
    POOR = 0
    DECENT = 1
    GOOD = 2
    EXCELLENT = 3
    SOLID = 4


# How each field is combined, and its name in the reference data.
def _range(key):
    return field(default=None, metadata={"combine": combine_range, "key": key})


def _value(key):
    return field(default=None, metadata={"combine": combine_value, "key": key})


def _set(key):
    return field(default=None, metadata={"combine": combine_set, "key": key})


@dataclass(slots=True)
class SuitSummary:
    shape: tuple | None = _range("shape")
    dummy_points: tuple | None = _range("dummy")
    long_hand_points: tuple | None = _range("long")
    quality: tuple | None = _range("quality")
    rule_of_9: int | None = _value("rule_of_9")
    losers: tuple | None = _range("losers")
    key_cards: frozenset | None = _set("key_cards")
    have_queen: bool | None = _value("queen")
    stopped: bool | None = _value("stopped")
    first_round_control: bool | None = _value("first_control")
    second_round_control: bool | None = _value("second_control")

    def get_shape(self):
        return UNKNOWN_SHAPE if self.shape is None else self.shape

    def get_quality(self):
        if self.quality is None:
            return SuitQuality.POOR, SuitQuality.SOLID
        return self.quality


def _new_suits():
    return [SuitSummary() for _ in SUITS]


@dataclass(slots=True)
class HandSummary:
    """Built up with the show_ methods and combine(). == compares everything."""

    points: tuple | None = _range("points")
    high_card_points: tuple | None = _range("hcp")
    starting_points: tuple | None = _range("starting")
    nt_long_hand_points: tuple | None = _range("nt_long")
    nt_dummy_points: tuple | None = _range("nt_dummy")
    losers: tuple | None = _range("losers")
    is_balanced: bool | None = _value("balanced")
    is_flat: bool | None = _value("flat")
    count_aces: frozenset | None = _set("aces")
    count_kings: frozenset | None = _set("kings")
    suits: list = field(default_factory=_new_suits)  # Indexed by Suit.

    def copy(self):
        result = copy(self)
        result.suits = [copy(suit) for suit in self.suits]
        return result

    # Showing widens what is already there.

    def _show_points(self, low, high):
        """Called whenever any kind of suit or hand points is shown."""
        self.points = combine_range(self.points, (low, high), SHOW)

    def show_high_card_points(self, low, high):
        self.high_card_points = combine_range(self.high_card_points, (low, high), SHOW)
        self._show_points(low, high)

    def show_starting_points(self, low, high):
        self.starting_points = combine_range(self.starting_points, (low, high), SHOW)
        self._show_points(low, high)

    def show_nt_long_hand_points(self, low, high):
        self.nt_long_hand_points = combine_range(self.nt_long_hand_points, (low, high), SHOW)

    def show_nt_dummy_points(self, low, high):
        self.nt_dummy_points = combine_range(self.nt_dummy_points, (low, high), SHOW)

    def show_losers(self, low, high):
        self.losers = combine_range(self.losers, (low, high), SHOW)

    def show_balanced(self, value):
        self.is_balanced = combine_value(self.is_balanced, value, SHOW)

    def show_flat(self, value):
        self.is_flat = combine_value(self.is_flat, value, SHOW)

    def show_count_aces(self, counts):
        self.count_aces = combine_set(self.count_aces, frozenset(counts), SHOW)

    def show_count_kings(self, counts):
        self.count_kings = combine_set(self.count_kings, frozenset(counts), SHOW)

    def show_shape(self, suit, low, high):
        summary = self.suits[suit]
        summary.shape = combine_range(summary.shape, (low, high), SHOW)

    def show_dummy_points(self, suit, low, high):
        summary = self.suits[suit]
        summary.dummy_points = combine_range(summary.dummy_points, (low, high), SHOW)
        self._show_points(low, high)

    def show_long_hand_points(self, suit, low, high):
        summary = self.suits[suit]
        summary.long_hand_points = combine_range(summary.long_hand_points, (low, high), SHOW)
        self._show_points(low, high)

    def show_quality(self, suit, low, high):
        summary = self.suits[suit]
        summary.quality = combine_range(summary.quality, (low, high), SHOW)

    def show_suit_losers(self, suit, low, high):
        summary = self.suits[suit]
        summary.losers = combine_range(summary.losers, (low, high), SHOW)

    def show_key_cards(self, suit, counts):
        summary = self.suits[suit]
        summary.key_cards = combine_set(summary.key_cards, frozenset(counts), SHOW)

    def show_have_queen(self, suit, value):
        summary = self.suits[suit]
        summary.have_queen = combine_value(summary.have_queen, value, SHOW)

    def show_stopped(self, suit, value):
        summary = self.suits[suit]
        summary.stopped = combine_value(summary.stopped, value, SHOW)

    def show_rule_of_9(self, suit, points):
        summary = self.suits[suit]
        summary.rule_of_9 = combine_value(summary.rule_of_9, points, SHOW)

    def show_first_round_control(self, suit, value):
        summary = self.suits[suit]
        summary.first_round_control = combine_value(summary.first_round_control, value, SHOW)

    def show_second_round_control(self, suit, value):
        summary = self.suits[suit]
        summary.second_round_control = combine_value(summary.second_round_control, value, SHOW)

    def combine(self, other, rule):
        for name, merge, _ in _HAND_FIELDS:
            setattr(self, name, merge(getattr(self, name), getattr(other, name), rule))
        for mine, theirs in zip(self.suits, other.suits):
            for name, merge, _ in _SUIT_FIELDS:
                setattr(mine, name, merge(getattr(mine, name), getattr(theirs, name), rule))
        self.trim_shape()

    def trim_shape(self):
        """Lowers each maximum that the minimums of the other suits rule out."""
        claimed = sum(suit.get_shape()[0] for suit in self.suits)
        for suit in self.suits:
            low, high = suit.get_shape()
            if high + claimed - low > 13:
                suit.shape = (low, 13 - claimed + low)

    def to_dict(self):
        """The form used in the reference data. Unknown values are left out."""
        result = _known(self, _HAND_FIELDS)
        for suit, summary in zip(SUITS, self.suits):
            if values := _known(summary, _SUIT_FIELDS):
                result[suit.name.title()] = values
        return result


def _table(kind):
    return tuple(
        (f.name, f.metadata["combine"], f.metadata["key"]) for f in fields(kind) if f.metadata
    )


_HAND_FIELDS = _table(HandSummary)
_SUIT_FIELDS = _table(SuitSummary)


def _known(summary, table):
    result = {}
    for name, _, key in table:
        value = getattr(summary, name)
        if value is None:
            continue
        if isinstance(value, frozenset):
            value = sorted(value)
        elif isinstance(value, tuple):
            value = [int(v) for v in value]
        result[key] = value
    return result
