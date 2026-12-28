"""The words for bids and suits that depend on how partner's opening was overcalled.

Bids:

    raise                        the cheapest bid in partner's suit
    jump raise                   one level higher
    cue bid                      the cheapest bid in their suit
    jump in their suit           one level higher
    lower new suit               the cheapest bid in the lower of the two unbid suits
    jump in lower new suit       one level higher; both also with "higher"

None of them goes above the 5 level.

The same suits in conditions: partner's suit, their suit, lower new suit, higher new suit.
"""

from typing import NamedTuple

from bridgit.model import Bid, Suit


def _cheapest(suit, over):
    bid = Bid(over.level, suit)
    return bid.level if bid > over else bid.level + 1


_HIGHEST = 5


class Overcall(NamedTuple):
    """Partner's bid and the suit bid by the opponent after it."""

    partner: Bid
    theirs: Bid

    @classmethod
    def all_over(cls, partner):
        for level in range(partner.level, 8):
            for suit in Suit:
                if cls.is_overcall(partner, bid := Bid(level, suit)):
                    yield cls(partner, bid)

    @staticmethod
    def is_overcall(partner, bid):
        """Not no-trump, and not a cue bid in partner's own suit."""
        return bid is not None and bid.suit not in (None, partner.suit) and bid > partner

    @property
    def suits(self):
        """Word -> suit, to use in conditions."""
        words = {"their suit": self.theirs.suit}
        if self.partner.suit is not None:
            words["partner's suit"] = self.partner.suit
            words["lower new suit"], words["higher new suit"] = (
                suit for suit in Suit if suit not in (self.partner.suit, self.theirs.suit)
            )
        return words

    def bids(self):
        """Word -> bid. The bid is None if it would be too high."""
        suits = self.suits
        words = {"cue bid": (self.theirs.suit, 0), "jump in their suit": (self.theirs.suit, 1)}
        if self.partner.suit is not None:
            words["raise"] = suits["partner's suit"], 0
            words["jump raise"] = suits["partner's suit"], 1
            for name in ("lower new suit", "higher new suit"):
                words[name] = suits[name], 0
                words[f"jump in {name}"] = suits[name], 1
        result = {}
        for word, (suit, jump) in words.items():
            level = _cheapest(suit, self.theirs) + jump
            result[word] = Bid(level, suit) if level <= _HIGHEST else None
        return result


BID_WORDS = {
    "raise", "jump raise", "cue bid", "jump in their suit", "lower new suit", "higher new suit",
    "jump in lower new suit", "jump in higher new suit",
}
