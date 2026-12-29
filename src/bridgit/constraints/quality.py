"""Suit quality and stoppers."""

from bridgit.inference import SuitQuality

from .base import HandConstraint, call_suit

__all__ = [
    "DECENT_PLUS_SUIT",
    "EXCELLENT_PLUS_SUIT",
    "GOOD_PLUS_SUIT",
    "OPPS_NOT_STOPPED",
    "OPPS_STOPPED",
    "ShowsOppsStopped",
    "ShowsQuality",
    "ShowsTopHonours",
    "bad_suit",
    "decent_plus_suit",
    "excellent_plus_suit",
    "good_plus_suit",
    "top_honours",
]


class ShowsQuality(HandConstraint):
    def __init__(self, suit, low, high):
        self._suit = suit
        self._min = low
        self._max = high

    def conforms(self, call, ps, hs):
        suit = call_suit(self._suit, call)
        if suit is None:
            return False
        low, high = hs.suits[suit].get_quality()
        return self._min <= high and self._max >= low

    def show(self, call, ps, hs):
        if (suit := call_suit(self._suit, call)) is not None:
            hs.show_quality(suit, self._min, self._max)

    def describe(self, call, ps):
        if (suit := call_suit(self._suit, call)) is None:
            return None
        low, high = self._min.name.lower(), self._max.name.lower()
        if self._max == SuitQuality.SOLID:
            return f"{suit.symbol} {low}+"
        if self._min == self._max:
            return f"{suit.symbol} {low}"
        return f"{suit.symbol} {low}–{high}"


class ShowsOppsStopped(HandConstraint):
    """Every suit the opponents have shown is stopped by one of the pair."""

    def __init__(self, desired):
        self._desired = desired

    def conforms(self, call, ps, hs):
        for suit in ps.opps_pair_state.shown_suits:
            mine = hs.suits[suit].stopped
            if mine is False and ps.partner.public_summary.suits[suit].stopped is not True:
                return not self._desired
            # An unknown stopper could be there.
        return self._desired

    def show(self, call, ps, hs):
        if not self._desired:
            return
        for suit in ps.opps_pair_state.shown_suits:
            if ps.partner.public_summary.suits[suit].stopped is None:
                hs.show_stopped(suit, True)

    def describe(self, call, ps):
        count = len(ps.opps_pair_state.shown_suits)
        if count == 0:
            return None
        if not self._desired:
            return "opponent suit not stopped"
        return "opponents suit stopped" if count == 1 else "opponents suits stopped"


class ShowsTopHonours(HandConstraint):
    """How many of the ace, king and queen a suit has. It shows nothing."""

    def __init__(self, suit, low, high):
        self._suit = suit
        self._min = low
        self._max = high

    def conforms(self, call, ps, hs):
        suit = call_suit(self._suit, call)
        if suit is None:
            return False
        summary = hs.suits[suit]
        if summary.key_cards is None or summary.have_queen is None:
            return True
        return any(
            self._min <= count + summary.have_queen <= self._max for count in summary.key_cards
        )

    def describe(self, call, ps):
        suit = call_suit(self._suit, call)
        if suit is None:
            return None
        count = f"{self._min}+" if self._max == 3 else f"{self._min}–{self._max}"
        return f"{count} top honours in {suit.symbol}"


def bad_suit(suit=None):
    return ShowsQuality(suit, SuitQuality.POOR, SuitQuality.POOR)


def decent_plus_suit(suit=None):
    return ShowsQuality(suit, SuitQuality.DECENT, SuitQuality.SOLID)


def good_plus_suit(suit=None):
    return ShowsQuality(suit, SuitQuality.GOOD, SuitQuality.SOLID)


def excellent_plus_suit(suit=None):
    return ShowsQuality(suit, SuitQuality.EXCELLENT, SuitQuality.SOLID)


def top_honours(low, high=3, suit=None):
    return ShowsTopHonours(suit, low, high)


DECENT_PLUS_SUIT = decent_plus_suit()
GOOD_PLUS_SUIT = good_plus_suit()
EXCELLENT_PLUS_SUIT = excellent_plus_suit()
OPPS_STOPPED = ShowsOppsStopped(True)
OPPS_NOT_STOPPED = ShowsOppsStopped(False)
