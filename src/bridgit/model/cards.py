"""Suits, strains, ranks and cards."""

from enum import IntEnum
from typing import NamedTuple

from .errors import FormatError

_RANK_LETTERS = "23456789TJQKA"


class Suit(IntEnum):
    CLUBS = 0
    DIAMONDS = 1
    HEARTS = 2
    SPADES = 3

    @property
    def letter(self):
        return "CDHS"[self]

    @property
    def symbol(self):
        return "♣♦♥♠"[self]

    @property
    def strain(self):
        return Strain(self)

    @property
    def is_major(self):
        return self >= Suit.HEARTS

    @property
    def is_minor(self):
        return self <= Suit.DIAMONDS


class Strain(IntEnum):
    CLUBS = 0
    DIAMONDS = 1
    HEARTS = 2
    SPADES = 3
    NOTRUMP = 4

    @property
    def letter(self):
        return ("C", "D", "H", "S", "NT")[self]

    @property
    def symbol(self):
        return ("♣", "♦", "♥", "♠", "NT")[self]

    @property
    def suit(self):
        """None for no-trump."""
        return None if self == Strain.NOTRUMP else Suit(self)


class Rank(IntEnum):
    TWO = 0
    THREE = 1
    FOUR = 2
    FIVE = 3
    SIX = 4
    SEVEN = 5
    EIGHT = 6
    NINE = 7
    TEN = 8
    JACK = 9
    QUEEN = 10
    KING = 11
    ACE = 12

    @property
    def letter(self):
        return _RANK_LETTERS[self]


# Lowest first, the order in which C# walks the suits.
SUITS = tuple(Suit)


class Card(NamedTuple):
    rank: Rank
    suit: Suit

    def __str__(self):
        return self.rank.letter + self.suit.letter


DECK = tuple(Card(rank, suit) for suit in SUITS for rank in Rank)


def parse_rank(letter):
    index = _RANK_LETTERS.find(letter) if len(letter) == 1 else -1
    if index < 0:
        raise FormatError(f"rank {letter} is invalid character")
    return Rank(index)
