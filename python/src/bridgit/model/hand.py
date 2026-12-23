"""A hand of thirteen cards."""

from .cards import SUITS, Card, Rank, Suit, parse_rank
from .errors import FormatError

# The order of the suits in a PBN hand.
PBN_SUIT_ORDER = (Suit.SPADES, Suit.HEARTS, Suit.DIAMONDS, Suit.CLUBS)

_POINTS = {Rank.ACE: 4, Rank.KING: 3, Rank.QUEEN: 2, Rank.JACK: 1}


class Hand(frozenset):
    """An immutable set of cards."""

    __slots__ = ()

    @classmethod
    def parse(cls, text):
        """Reads a PBN hand. "-" means an unknown hand and gives None."""
        if text is None:
            raise TypeError("hand text is required")
        if text == "-":
            return None
        suits = text.split(".")
        if len(suits) != len(PBN_SUIT_ORDER):
            raise FormatError("handString does not contain four suits")
        cards = set()
        for suit, ranks in zip(PBN_SUIT_ORDER, suits):
            for letter in ranks:
                card = Card(parse_rank(letter), suit)
                if card in cards:
                    raise FormatError(f"Duplicate card {card} in {text}")
                cards.add(card)
        if len(cards) != 13:
            raise FormatError(f"hand {text} contains {len(cards)} cards.  Should have 13.")
        return cls(cards)

    def __str__(self):
        return ".".join(
            "".join(card.rank.letter for card in sorted(self.in_suit(suit), reverse=True))
            for suit in PBN_SUIT_ORDER
        )

    def in_suit(self, suit):
        return [card for card in self if card.suit == suit]

    def counts_by_suit(self):
        return {suit: len(self.in_suit(suit)) for suit in SUITS}

    def high_card_points(self, suit=None):
        return sum(_POINTS.get(c.rank, 0) for c in self if suit is None or c.suit == suit)

    def length_points(self):
        """One point for each card after the fourth in a suit."""
        return sum(max(count - 4, 0) for count in self.counts_by_suit().values())

    @property
    def is_balanced(self):
        """No void, no singleton and at most one doubleton."""
        counts = sorted(self.counts_by_suit().values())
        return counts[0] >= 2 and counts[1] >= 3

    @property
    def is_4333(self):
        return min(self.counts_by_suit().values()) == 3

    def is_good_suit(self, suit):
        """Two of the top three honours, or three of the top five."""
        ranks = [card.rank for card in self.in_suit(suit)]
        return sum(r >= Rank.QUEEN for r in ranks) >= 2 or sum(r >= Rank.TEN for r in ranks) >= 3

    def losers(self, suit=None):
        if suit is None:
            return sum(self.losers(s) for s in SUITS)
        losers = min(len(self.in_suit(suit)), 3)
        if losers == 3 and Card(Rank.QUEEN, suit) in self:
            losers -= 1
        if losers >= 2 and Card(Rank.KING, suit) in self:
            losers -= 1
        if losers >= 1 and Card(Rank.ACE, suit) in self:
            losers -= 1
        return losers
