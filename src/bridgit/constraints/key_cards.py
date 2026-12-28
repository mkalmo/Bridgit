"""Aces, kings and key cards, for one hand and for the pair."""

from .base import HandConstraint

__all__ = [
    "KeyCards",
    "Kings",
    "PairKeyCards",
    "PairKings",
    "aces",
    "key_cards",
    "kings",
    "pair_aces",
    "pair_key_cards",
    "pair_kings",
]


def _count_text(counts, noun):
    plural = "" if tuple(counts) == (1,) else "s"
    return f"{' or '.join(map(str, counts))} {noun}{plural}"


def _key_card_text(trump, have_queen, counts):
    if trump is None:
        return _count_text(counts, "Ace")
    text = _count_text(counts, "key card")
    if have_queen is None:
        return text
    return text + (" and queen" if have_queen else " no queen")


class KeyCards(HandConstraint):
    """Key cards for a trump suit, or aces when there is none."""

    def __init__(self, trump, have_queen, *counts):
        self._trump = trump
        self._have_queen = have_queen
        self._counts = tuple(dict.fromkeys(counts))  # Unique, in the given order.

    def conforms(self, call, ps, hs):
        known = hs.count_aces
        if self._trump is not None:
            suit = hs.suits[self._trump]
            if self._have_queen is not None:
                if suit.have_queen is None:
                    return True
                if suit.have_queen != self._have_queen:
                    return False
            known = suit.key_cards
        return known is None or not known.isdisjoint(self._counts)

    def show(self, call, ps, hs):
        if self._trump is None:
            hs.show_count_aces(self._counts)
        else:
            hs.show_key_cards(self._trump, self._counts)
            if self._have_queen is not None:
                hs.show_have_queen(self._trump, self._have_queen)

    def describe(self, call, ps):
        return _key_card_text(self._trump, self._have_queen, self._counts)


class Kings(HandConstraint):
    def __init__(self, *counts):
        self._counts = tuple(dict.fromkeys(counts))

    def conforms(self, call, ps, hs):
        return hs.count_kings is None or not hs.count_kings.isdisjoint(self._counts)

    def show(self, call, ps, hs):
        hs.show_count_kings(self._counts)

    def describe(self, call, ps):
        return _count_text(self._counts, "King")


def _pair_total_possible(counts, ours, partners):
    """Whether our count and partner's can add up to one of `counts`."""
    if ours is None:
        return partners is None or max(counts) >= min(partners)
    if partners is None:
        return max(counts) >= min(ours)
    return any(a + b in counts for a in ours for b in partners)


class PairKeyCards(HandConstraint):
    def __init__(self, trump, have_queen, *counts):
        self._trump = trump
        self._have_queen = have_queen
        self._counts = counts

    def conforms(self, call, ps, hs):
        theirs = ps.partner.public_summary
        if self._trump is None:
            ours, partners = hs.count_aces, theirs.count_aces
            queen = partner_queen = None
        else:
            ours = hs.suits[self._trump].key_cards
            queen = hs.suits[self._trump].have_queen
            partners = theirs.suits[self._trump].key_cards
            partner_queen = theirs.suits[self._trump].have_queen
        # The queen only counts once both hands' key cards are known something of.
        if ours is not None and partners is not None:
            if self._have_queen is False and (queen is True or partner_queen is True):
                return False
            if self._have_queen is True and queen is False and partner_queen is False:
                return False
        return _pair_total_possible(self._counts, ours, partners)

    def describe(self, call, ps):
        return _key_card_text(self._trump, self._have_queen, self._counts)


class PairKings(HandConstraint):
    def __init__(self, *counts):
        self._counts = counts

    def conforms(self, call, ps, hs):
        partners = ps.partner.public_summary.count_kings
        return _pair_total_possible(self._counts, hs.count_kings, partners)

    def describe(self, call, ps):
        return _count_text(self._counts, "King")


def key_cards(suit, a, b, have_queen=None):
    return KeyCards(suit, have_queen, a, b)


def aces(*counts):
    return KeyCards(None, None, *counts)


def kings(*counts):
    return Kings(*counts)


def pair_key_cards(suit, have_queen, *counts):
    return PairKeyCards(suit, have_queen, *counts)


def pair_aces(*counts):
    return PairKeyCards(None, None, *counts)


def pair_kings(*counts):
    return PairKings(*counts)
