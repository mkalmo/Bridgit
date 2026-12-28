"""What a partnership has established."""

from bridgit.model import SUITS, Bid


def _shown_by(call, summary):
    """The suits a call has shown, lowest first."""
    for suit in SUITS:
        shape = summary.suits[suit].shape
        if shape is not None:
            needed = 2 if isinstance(call, Bid) and call.suit == suit else 4
            if shape[0] >= needed:
                yield suit


class PairState:
    def __init__(self, side, system, vulnerable):
        self.side = side
        self.system = system
        self.vulnerable = vulnerable
        self.forced_to_game = False
        self.forced_position = None
        self.forced_through_round = 0
        self.trump_suit = None
        self.last_shown_suit = None
        self._first_to_show = {}  # Suit -> Position, in the order shown.

    @property
    def shown_suits(self):
        return list(self._first_to_show)

    def first_to_show(self, suit):
        return self._first_to_show.get(suit)

    def have_shown_suit(self, suit):
        return suit in self._first_to_show

    def is_forced_to_bid(self, ps):
        return ps is self.forced_position and ps.bid_round <= self.forced_through_round

    def update_shown_suits(self, call, ps, summary):
        for suit in _shown_by(call, summary):
            self._first_to_show.setdefault(suit, ps)

    def update_last_shown_suit(self, call, summary):
        for suit in _shown_by(call, summary):
            self.last_shown_suit = suit

    def update_properties(self, details):
        properties = details.properties
        if properties is None:
            return
        if properties.forcing_to_game:
            self.forced_to_game = True
        if properties.forcing_1_round:
            self.forced_position = details.position.partner
            self.forced_through_round = self.forced_position.bid_round
        if properties.trump_suit is not None:
            self.trump_suit = properties.trump_suit
