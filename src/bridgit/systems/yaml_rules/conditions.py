"""The notation of the Condition field, turned into constraints.

Terms are joined with "&". There is no "or": write another record instead.

    hcp 15-17            high card points
    points 8+            high cards plus length
    dummy points 8-9     in support of the suit bid
    hearts 4, spades 0-3, clubs 5+
    hearts >= spades     longer or equal; also >
    hearts better than spades        longer, or as long and stronger
    hearts better than or equal to spades
    longest suit clubs   longer than every other suit
    pair hearts 8+       the two hands together; "pair hearts 0-7" for no fit
    pair points 25-31    both hands, counted for the suit bid
    balanced, flat       also "not balanced", "not flat"

    decent spades        the quality of the suit, at least; also good, excellent

Aces and kings, where counts are "3", "0-3" or "1 or 4":

    aces 1, pair aces 3-4, kings 1, pair kings 4

About the auction, not the hand:

    not a jump, single jump, jump of 1 or 2
    level 2-3, level 2+              the level of the bid itself
    not their suit                   the opponents have not shown the suit bid
    opponents hold the contract
    forced to bid
    partner bid 1NT or 2NT           also "partner did not bid 1NT or 2NT"

Opponents stopped is about both: every suit they have shown is stopped.

    opponents stopped

Once a suit is agreed it is called trumps:

    trumps 4+, pair trumps 9+
    pair trump points 32+            both hands, counted for trumps
    key cards 1 or 4                 also "with queen", "without queen"
    pair key cards 5 with queen
    contract in trumps               the auction, not the hand

In a table for one overcall (Overcalled in rule_book.py) there are more suits:

    pair partner's suit 8+
    support points 11+               dummy points in partner's suit
    lower new suit 4                 the lower of the two unbid suits
    higher new suit >= lower new suit
    partner bid 1C or 1D             leaves the record out after other bids
    they bid 1H                      also "did not bid"

A table can also have names of its own for conditions, see Names in rule_book.py.
"""

import re

from bridgit.constraints import (
    BALANCED,
    FLAT,
    IS_FORCED_TO_BID,
    IS_NON_JUMP,
    IS_NOT_CUE_BID,
    IS_OPPS_CONTRACT,
    IS_SINGLE_JUMP,
    NOT_BALANCED,
    NOT_FLAT,
    OPPS_STOPPED,
    KeyCards,
    PairKeyCards,
    ShowsBetterSuit,
    ShowsLongestSuit,
    SimpleStaticConstraint,
    decent_plus_suit,
    dummy_points,
    excellent_plus_suit,
    fit,
    good_plus_suit,
    high_card_points,
    is_jump,
    kings,
    pair_kings,
    pair_points,
    points,
    shape,
)
from bridgit.model import Strain, Suit, parse_call


def _low_notrump(ps):
    bid = ps.partner.bid
    return bid is not None and bid.strain == Strain.NOTRUMP and bid.level < 3


_SUITS = {suit.name.lower(): suit for suit in Suit}
WORDS = {
    "balanced": BALANCED,
    "not balanced": NOT_BALANCED,
    "flat": FLAT,
    "not flat": NOT_FLAT,
    "not a jump": IS_NON_JUMP,
    "single jump": IS_SINGLE_JUMP,
    "jump of 1 or 2": is_jump(1, 2),
    "not their suit": IS_NOT_CUE_BID,
    "opponents stopped": OPPS_STOPPED,
    "opponents hold the contract": IS_OPPS_CONTRACT,
    "forced to bid": IS_FORCED_TO_BID,
    "partner bid 1NT or 2NT": SimpleStaticConstraint(lambda call, ps: _low_notrump(ps)),
    "partner did not bid 1NT or 2NT": SimpleStaticConstraint(
        lambda call, ps: not _low_notrump(ps)
    ),
}
# Only one of these can be true, so a bid can have a different meaning in each.
_CASES = ("partner bid 1NT or 2NT", "partner did not bid 1NT or 2NT")
_QUALITIES = {"decent": decent_plus_suit, "good": good_plus_suit, "excellent": excellent_plus_suit}
_POINTS = {"hcp": high_card_points, "points": points, "dummy points": dummy_points}
_MAX_POINTS = 40
_MAX_PAIR_POINTS = 100
_MAX_LENGTH = 13

_COMPARISON = re.compile(r"(.+) (>=|>|better than or equal to|better than) (.+)")
_BID_BY = re.compile(r"(partner|they) (bid|did not bid) (\w+(?: or \w+)*)")
_RANGE = re.compile(r"(.+) (\d+)(?:(\+)|-(\d+))?")
_COUNTS = re.compile(
    r"((?:pair )?(?:key cards|kings|aces)) (\d)(?:-(\d)|((?: or \d)+))?(?: (with|without) queen)?"
)


def _terms(text):
    return [] if text is None else [" ".join(term.split()) for term in str(text).split("&")]


def expand(text, words):
    """The condition with every term that is a name replaced by what it means."""
    if not words:
        return text
    return " & ".join(words.get(term, term) for term in _terms(text)) or None


def parse_condition(text, trump=None, overcall=None):
    """The constraints of a condition. An empty one fits every hand."""
    return [
        _parse_term(term, trump, overcall)
        for term in _terms(text)
        if overcall is None or not _is_bid_by(term)
    ]


def _is_bid_by(term):
    return term not in WORDS and _BID_BY.fullmatch(term)


def fits_overcall(text, overcall):
    """False if a term such as "they bid 1H" is not true of this overcall."""
    if overcall is None:
        return True
    for match in filter(None, map(_is_bid_by, _terms(text))):
        bid = overcall.partner if match[1] == "partner" else overcall.theirs
        named = bid in [parse_call(name) for name in match[3].split(" or ")]
        if named != (match[2] == "bid"):
            return False
    return True


def case_of(text):
    """The constraint of _CASES that a condition has, or None."""
    terms = _terms(text)
    return next((WORDS[case] for case in _CASES if case in terms), None)


def _parse_term(term, trump, overcall):
    if term in WORDS:
        return WORDS[term]
    if trump is None and re.search(r"\b(trumps?|key cards)\b", term):
        raise ValueError(f"{term!r} needs an agreed suit, see the Trump field")
    if term == "contract in trumps":
        return SimpleStaticConstraint(lambda call, ps: _contract_in(trump, ps))
    if match := _COUNTS.fullmatch(term):
        return _parse_counts(term, trump, *match.groups())
    suits = _SUITS | (overcall.suits if overcall else {})
    if match := _COMPARISON.fullmatch(term):
        longer, operator, shorter = match.groups()
        if longer in suits and shorter in suits and suits[longer] != suits[shorter]:
            longer, shorter = suits[longer], suits[shorter]
            on_equal = shorter if operator in (">", "better than") else longer
            length_only = operator in (">", ">=")
            return ShowsBetterSuit(longer, shorter, on_equal, length_only=length_only)
    if trump is not None:
        suits["trumps"] = trump
    quality, _, suit = term.partition(" ")
    if quality in _QUALITIES and suit in suits:
        return _QUALITIES[quality](suits[suit])
    if term.startswith("longest suit ") and (suit := _SUITS.get(term[13:])) is not None:
        return ShowsLongestSuit(suit)
    if match := _RANGE.fullmatch(term):
        subject, low, plus, high = match.groups()
        low = int(low)
        if subject in ("pair points", "pair trump points"):
            limits = _range(term, low, plus, high, _MAX_PAIR_POINTS)
            return pair_points(trump if subject == "pair trump points" else None, limits)
        if subject == "level":
            limits = _range(term, low, plus, high, 7)
            return SimpleStaticConstraint(lambda call, ps: limits[0] <= call.level <= limits[1])
        if subject == "support points" and "partner's suit" in suits:
            limits = _range(term, low, plus, high, _MAX_POINTS)
            return dummy_points(suits["partner's suit"], limits)
        if subject.startswith("pair ") and (suit := suits.get(subject[5:])) is not None:
            if plus:
                return fit(low, suit)
            if low == 0 and high is not None:
                return fit(int(high) + 1, suit, False)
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
    elif subject.endswith("aces"):
        if queen is None and max(counts) <= 4:
            return (PairKeyCards if subject.startswith("pair") else KeyCards)(None, None, *counts)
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
