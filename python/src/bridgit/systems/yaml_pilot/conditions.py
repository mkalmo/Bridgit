"""The notation of the Condition field, turned into constraints.

Terms are joined with "&". There is no "or": write another record instead.

    hcp 15-17            high card points
    points 8+            high cards plus length
    dummy points 8-9     in support of the suit bid
    hearts 4, spades 0-3, clubs 5+
    hearts >= spades     longer or equal; also >
    longest suit clubs   longer than every other suit
    pair hearts 8+       the two hands together
    pair points 25-31    both hands, counted for the suit bid
    balanced, flat       also "not balanced", "not flat"

Aces and kings, where counts are "3", "0-3" or "1 or 4":

    kings 1, pair kings 4

Once a suit is agreed it is called trumps:

    trumps 4+, pair trumps 9+
    pair trump points 32+            both hands, counted for trumps
    key cards 1 or 4                 also "with queen", "without queen"
    pair key cards 5 with queen
    contract in trumps               the auction, not the hand
    not a jump                       the same
"""

import re

from bridgit.constraints import (
    BALANCED,
    FLAT,
    IS_NON_JUMP,
    NOT_BALANCED,
    NOT_FLAT,
    KeyCards,
    PairKeyCards,
    ShowsBetterSuit,
    ShowsLongestSuit,
    SimpleStaticConstraint,
    dummy_points,
    fit,
    high_card_points,
    kings,
    pair_kings,
    pair_points,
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
    "not a jump": IS_NON_JUMP,
}
_POINTS = {"hcp": high_card_points, "points": points, "dummy points": dummy_points}
_MAX_POINTS = 40
_MAX_PAIR_POINTS = 100
_MAX_LENGTH = 13

_COMPARISON = re.compile(r"(\w+) (>=|>) (\w+)")
_RANGE = re.compile(r"(.+) (\d+)(?:(\+)|-(\d+))?")
_COUNTS = re.compile(
    r"((?:pair )?(?:key cards|kings)) (\d)(?:-(\d)|((?: or \d)+))?(?: (with|without) queen)?"
)


def parse_condition(text, trump=None):
    """The constraints of a condition. An empty one fits every hand."""
    if text is None:
        return []
    return [_parse_term(" ".join(term.split()), trump) for term in str(text).split("&")]


def _parse_term(term, trump):
    if term in _WORDS:
        return _WORDS[term]
    if trump is None and re.search(r"\b(trumps?|key cards)\b", term):
        raise ValueError(f"{term!r} needs an agreed suit, see the Trump field")
    if term == "contract in trumps":
        return SimpleStaticConstraint(lambda call, ps: _contract_in(trump, ps))
    if match := _COUNTS.fullmatch(term):
        return _parse_counts(term, trump, *match.groups())
    suits = _SUITS if trump is None else _SUITS | {"trumps": trump}
    if match := _COMPARISON.fullmatch(term):
        longer, operator, shorter = match.groups()
        if longer in _SUITS and shorter in _SUITS and longer != shorter:
            longer, shorter = _SUITS[longer], _SUITS[shorter]
            on_equal = longer if operator == ">=" else shorter
            return ShowsBetterSuit(longer, shorter, on_equal, length_only=True)
    if term.startswith("longest suit ") and (suit := _SUITS.get(term[13:])) is not None:
        return ShowsLongestSuit(suit)
    if match := _RANGE.fullmatch(term):
        subject, low, plus, high = match.groups()
        low = int(low)
        if subject in ("pair points", "pair trump points"):
            limits = _range(term, low, plus, high, _MAX_PAIR_POINTS)
            return pair_points(trump if subject == "pair trump points" else None, limits)
        if subject.startswith("pair ") and (suit := suits.get(subject[5:])) is not None:
            if plus:
                return fit(low, suit)
        elif subject in _POINTS:
            return _POINTS[subject](*_range(term, low, plus, high, _MAX_POINTS))
        elif subject in suits:
            return shape(suits[subject], *_range(term, low, plus, high, _MAX_LENGTH))
    raise ValueError(f"can not read the condition {term!r}")


def _parse_counts(term, trump, subject, first, last, others, queen):
    counts = [int(first)]
    if last:
        low, high = _range(term, int(first), None, last, 5)
        counts = range(low, high + 1)
    elif others:
        counts += map(int, others.split(" or ")[1:])
    if subject.endswith("kings"):
        if queen is None and max(counts) <= 4:
            return (pair_kings if subject.startswith("pair") else kings)(*counts)
    elif max(counts) <= 5:
        have_queen = None if queen is None else queen == "with"
        kind = PairKeyCards if subject.startswith("pair") else KeyCards
        return kind(trump, have_queen, *counts)
    raise ValueError(f"can not read the condition {term!r}")


def _contract_in(trump, ps):
    contract = ps.contract
    return contract.bid is not None and contract.is_ours(ps.direction) and contract.bid.suit == trump


def _range(term, low, plus, high, limit):
    high = limit if plus else low if high is None else int(high)
    if not low <= high <= limit:
        raise ValueError(f"the range in {term!r} is not possible")
    return low, high
