"""The auction as it is being bid."""

from bridgit.model import Bid, ContractState, Direction, Pair, Vulnerable

from .pair import PairState
from .position import Position


def _vulnerable(game, side):
    own = Vulnerable.NS if side is Pair.NS else Vulnerable.EW
    return game.vulnerable in (Vulnerable.ALL, own)


class BiddingState:
    """`system` has get_position_calls(ps). The game is read, not changed.

    With log_rules, every PositionCalls records the rules it looked at.
    """

    def __init__(self, game, system, log_rules=False):
        self.log_rules = log_rules
        self.contract = ContractState()
        self.opening_bid = None
        self.opener = None
        self._choices = None
        pairs = [PairState(side, system, _vulnerable(game, side)) for side in Pair]
        self.positions = {}
        direction = game.dealer
        for seat in range(1, 5):
            self.positions[direction] = Position(
                self, pairs[direction.pair], direction, seat, game.deal[direction]
            )
            direction = direction.lho
        for direction in Direction:
            ps = self.positions[direction]
            ps.partner = self.positions[direction.partner]
            ps.lho = self.positions[direction.lho]
            ps.rho = self.positions[direction.rho]
        self.dealer = self.next_to_act = self.positions[game.dealer]
        for call in game.auction.calls:
            self.make_call(call)

    def choices(self):
        if self._choices is None:
            self._choices = self.next_to_act.get_position_calls()
        return self._choices

    def make_call(self, call):
        """Makes any legal call, known to the system or not."""
        self.contract.validate_call(call, self.next_to_act.direction)
        choices = self.choices()
        if call not in choices:
            choices.add_placeholder(call)
        self.make_choice(choices[call])

    def make_choice(self, details):
        """Makes a call taken from the current choices()."""
        if details.group.choices is not self._choices:
            raise ValueError("That call is not one of the current choices")
        ps = details.position
        # C# quirk: what the call shows is worked out before the contract has it.
        ps.make_call(details)
        self.contract.make_call(details.call, ps.direction)
        if self.opening_bid is None and isinstance(details.call, Bid):
            self.opening_bid = details.call
            self.opener = ps
        self.next_to_act = self.next_to_act.lho
        self._choices = None

    def update_from_first_bid(self):
        """Re-reads every call, in order, until no summary or rule changes."""
        for _ in range(50):
            changed = False
            ps = self.dealer
            index = 0
            # C# quirk: old calls are judged against the auction as it is now.
            while index < len(ps.calls):
                changed |= ps.update_until_stable(ps.calls[index])
                ps = ps.lho
                if ps is self.dealer:
                    index += 1
            if not changed:
                return
        raise RuntimeError("Unable to resolve to a stable state")
