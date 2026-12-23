"""A minimal seat for testing constraints without the engine."""

from bridgit.inference import HandSummary
from bridgit.model import ContractState, Direction


class FakePair:
    def __init__(self):
        self.shown = {}  # Suit -> the position that showed it first, in order.
        self.last_shown_suit = None
        self.forced_to_game = False

    @property
    def shown_suits(self):
        return list(self.shown)

    def first_to_show(self, suit):
        return self.shown.get(suit)

    def have_shown_suit(self, suit):
        return suit in self.shown


class FakePosition:
    def __init__(self, direction, seat, pair_state):
        self.direction = direction
        self.seat = seat
        self.pair_state = pair_state
        self.public_summary = HandSummary()
        self.contract = ContractState()
        self.opening_bid = None
        self.bid = None
        self.is_vulnerable = False
        self.is_opponents_contract = False
        self.forced_to_bid = False
        self.calls = []
        self.reverse = False

    def get_bid_history(self, level):
        return self.calls[-1 - level] if level < len(self.calls) else None

    def is_reverse(self, call):
        return self.reverse

    def is_valid_next_call(self, call):
        return self.contract.is_valid(call, self.direction)


def table():
    """Four seats, N dealing, wired to each other."""
    pairs = FakePair(), FakePair()
    seats = [FakePosition(d, d + 1, pairs[d.pair]) for d in Direction]
    for seat in seats:
        d = seat.direction
        seat.partner, seat.lho, seat.rho = seats[d.partner], seats[d.lho], seats[d.rho]
        seat.opps_pair_state = pairs[d.lho.pair]
    return seats
