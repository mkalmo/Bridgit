"""The contract and the rules for which calls are legal."""

from enum import Enum

from .calls import DOUBLE, PASS, REDOUBLE, Bid, parse_call
from .cards import Strain
from .errors import AuctionError, FormatError


class Risk(Enum):
    UNDOUBLED = ""
    DOUBLED = "X"
    REDOUBLED = "XX"


class Contract:
    """A final contract. Without a bid it is passed out."""

    def __init__(self, bid=None, risk=Risk.UNDOUBLED):
        self.bid = bid
        self.risk = risk

    @classmethod
    def parse(cls, text):
        if text == "Pass":
            return cls()
        if len(text) < 2:
            raise FormatError(f"Invalid contract {text}")
        length = 3 if text[1] == "N" else 2
        bid = parse_call(text[:length])
        if not isinstance(bid, Bid):
            raise FormatError(f"Contract can not be {text}")
        try:
            risk = Risk(text[length:].strip())
        except ValueError:
            raise FormatError(f"Invalid risk in {text}.  Must be X or XX or nothing.") from None
        return cls(bid, risk)

    def __str__(self):
        return "Pass" if self.bid is None else f"{self.bid}{self.risk.value}"


class ContractState(Contract):
    """The contract while the auction is in progress."""

    def __init__(self):
        super().__init__()
        self.last_bid_by = None
        self.declarer = None
        self.calls_remaining = 4
        # For each strain, the first player of each side to name it.
        self._first_to_name = {}

    @classmethod
    def from_calls(cls, dealer, calls):
        """Replays an auction, raising AuctionError at the first illegal call."""
        contract = cls()
        direction = dealer
        for call in calls:
            contract.make_call(call, direction)
            direction = direction.lho
        return contract

    @property
    def pass_ends_auction(self):
        return self.calls_remaining == 1

    @property
    def auction_complete(self):
        return self.calls_remaining == 0

    @property
    def passed_out(self):
        return self.auction_complete and self.bid is None

    def is_ours(self, direction):
        return self.declarer is not None and self.declarer in (direction, direction.partner)

    def is_opponents(self, direction):
        return self.declarer is not None and not self.is_ours(direction)

    def call_error(self, call, by):
        """Why the call is illegal, or None if it is legal."""
        if self.auction_complete:
            return "Auction is complete.  No more calls allowed"
        if call == PASS:
            return None
        if call == DOUBLE:
            if self.risk != Risk.UNDOUBLED:
                return f"Can not double contract that is currently {self.risk.name.title()}."
            # C# quirk: with no bid yet there is no declarer, so a double is allowed.
            if self.is_ours(by):
                return "Can not double own side's contract"
            return None
        if call == REDOUBLE:
            if self.risk != Risk.DOUBLED:
                return f"Can not redouble contract that is currently {self.risk.name.title()}."
            if self.is_opponents(by):
                return "Can not redouble contract.  Contract is opponents."
            return None
        if self.bid is not None and call <= self.bid:
            return f"Bid {call} is lower than current contract of {self.bid}"
        return None

    def is_valid(self, call, by):
        return self.call_error(call, by) is None

    def validate_call(self, call, by):
        error = self.call_error(call, by)
        if error is not None:
            raise AuctionError(f"{call} is invalid by {by} over {self}:  {error}")

    def make_call(self, call, by):
        self.validate_call(call, by)
        if call == PASS:
            self.calls_remaining -= 1
        elif call == DOUBLE:
            self.risk = Risk.DOUBLED
            self.calls_remaining = 3
        elif call == REDOUBLE:
            self.risk = Risk.REDOUBLED
            # C# crashes on a redouble with no bid. Here the auction goes on.
            ends = self.bid is not None and self.bid == Bid(7, Strain.NOTRUMP)
            self.calls_remaining = 0 if ends else 3
        else:
            self._make_bid(call, by)

    def _make_bid(self, bid, by):
        self.bid = bid
        self.last_bid_by = by
        self.risk = Risk.UNDOUBLED
        self.calls_remaining = 3
        # The declarer is the first of the bidding side to have named the strain.
        named = self._first_to_name.setdefault(bid.strain, [])
        for direction in named:
            if direction in (by, by.partner):
                self.declarer = direction
                return
        named.append(by)
        self.declarer = by

    def is_jump(self, bid):
        """The number of levels skipped, 0 for the cheapest bid in that strain."""
        return bid.level - 1 if self.bid is None else bid.jump_over(self.bid)

    def next_available_bid(self, strain):
        """The cheapest bid in a strain (or suit) over the current bid.

        None if there is no bid to go over, or no room left.
        """
        if self.auction_complete or self.bid is None:
            return None
        bid = Bid(self.bid.level, strain)
        if bid > self.bid:
            return bid
        return None if bid.level == 7 else Bid(bid.level + 1, strain)
