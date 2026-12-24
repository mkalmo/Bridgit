"""The notation of the Condition field, turned into constraints.

Terms are joined with "&". There is no "or": write another record instead.

    hcp 15-17            high card points
    points 8+            high cards plus length
    dummy points 8-9     in support of the suit bid
    hearts 4, spades 0-3, clubs 5+
    hearts >= spades     longer or equal; also >
    pair hearts 8+       the two hands together
    balanced, flat       also "not balanced", "not flat"
"""

import re

from bridgit.constraints import (
    BALANCED,
    FLAT,
    NOT_BALANCED,
    NOT_FLAT,
    ShowsBetterSuit,
    dummy_points,
    fit,
    high_card_points,
    points,
    shape,
)
from bridgit.model import Suit

_SUITS = {suit.name.lower(): suit for suit in Suit}
_WORDS = {
    "balanced": BALANCED,
    "not balanced": NOT_BALANCED,
    "flat": FLAT,
    "not flat": NOT_FLAT,
}
_POINTS = {"hcp": high_card_points, "points": points, "dummy points": dummy_points}
_MAX_POINTS = 40
_MAX_LENGTH = 13

_COMPARISON = re.compile(r"(\w+) (>=|>) (\w+)")
_RANGE = re.compile(r"(.+) (\d+)(?:(\+)|-(\d+))?")


def parse_condition(text):
    """The constraints of a condition. An empty one fits every hand."""
    if text is None:
        return []
    return [_parse_term(" ".join(term.split())) for term in str(text).split("&")]


def _parse_term(term):
    if term in _WORDS:
        return _WORDS[term]
    if match := _COMPARISON.fullmatch(term):
        longer, operator, shorter = match.groups()
        if longer in _SUITS and shorter in _SUITS and longer != shorter:
            longer, shorter = _SUITS[longer], _SUITS[shorter]
            on_equal = longer if operator == ">=" else shorter
            return ShowsBetterSuit(longer, shorter, on_equal, length_only=True)
    if match := _RANGE.fullmatch(term):
        subject, low, plus, high = match.groups()
        low = int(low)
        if subject.startswith("pair ") and (suit := _SUITS.get(subject[5:])) is not None:
            if plus:
                return fit(low, suit)
        elif subject in _POINTS:
            return _POINTS[subject](*_range(term, low, plus, high, _MAX_POINTS))
        elif subject in _SUITS:
            return shape(_SUITS[subject], *_range(term, low, plus, high, _MAX_LENGTH))
    raise ValueError(f"can not read the condition {term!r}")


def _range(term, low, plus, high, limit):
    high = limit if plus else low if high is None else int(high)
    if not low <= high <= limit:
        raise ValueError(f"the range in {term!r} is not possible")
    return low, high
