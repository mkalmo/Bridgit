"""One seat. Implements constraints.PositionView."""

from enum import Enum

from bridgit.inference import CombineRule, HandSummary, evaluate
from bridgit.model import DOUBLE, PASS, Bid


class Role(Enum):
    OPENER = 1
    OVERCALLER = 2
    RESPONDER = 3
    ADVANCER = 4


class Position:
    def __init__(self, bidding_state, pair_state, direction, seat, hand):
        self.bidding_state = bidding_state
        self.pair_state = pair_state
        self.direction = direction
        self.seat = seat
        self.role = Role.OPENER  # Until someone else opens.
        self.calls = []  # CallDetails
        self.public_summary = HandSummary()
        self.private_summary = None if hand is None else evaluate(hand)
        # RoleRound counts from the call with which the role was taken on.
        self._role_assigned = False
        self._role_offset = 0
        self.partner = self.lho = self.rho = None  # Set by BiddingState.

    @property
    def has_hand(self):
        return self.private_summary is not None

    @property
    def contract(self):
        return self.bidding_state.contract

    @property
    def opening_bid(self):
        return self.bidding_state.opening_bid

    @property
    def opps_pair_state(self):
        return self.rho.pair_state

    @property
    def passed(self):
        return not self.calls or self.calls[-1].call == PASS

    @property
    def is_passed_hand(self):
        return bool(self.calls) and self.calls[0].call == PASS

    @property
    def doubled(self):
        return bool(self.calls) and self.calls[-1].call == DOUBLE

    @property
    def last_call(self):
        return self.calls[-1].call if self.calls else None

    @property
    def bid(self):
        call = self.last_call
        return call if isinstance(call, Bid) else None

    @property
    def is_vulnerable(self):
        return self.pair_state.vulnerable

    @property
    def is_opponents_contract(self):
        return self.contract.is_opponents(self.direction)

    @property
    def bid_round(self):
        return len(self.calls) + 1

    @property
    def role_round(self):
        return self.bid_round - self._role_offset

    @property
    def forced_to_bid(self):
        # C# quirk: meant to be false once the right-hand opponent has acted, but
        # the test compares unrelated types, so the opponent is ignored.
        return self.pair_state.is_forced_to_bid(self)

    def get_bid_history(self, level):
        return self.calls[-1 - level].call if level < len(self.calls) else None

    def is_valid_next_call(self, call):
        return self.contract.is_valid(call, self.direction)

    def is_reverse(self, call):
        # C# quirk: when a call is re-evaluated, the latest bid is the reverse
        # itself, so reverse rules are pruned and show nothing.
        if not isinstance(call, Bid) or call.suit is None:
            return False
        for details in reversed(self.calls):
            last = details.call
            if isinstance(last, Bid):
                return (
                    last.level == call.level - 1
                    and last.suit is not None
                    and last.suit < call.suit
                    and self.contract.is_jump(call) == 0
                    and self.pair_state.first_to_show(call.suit) is None
                )
        return False

    def private_hand_conforms(self, rule):
        return self.has_hand and rule.satisfies_hand(self, self.private_summary)

    def private_hand_failing(self, rule):
        return rule.failing_hand(self, self.private_summary)

    def get_position_calls(self):
        if self.partner.calls:
            factory = self.partner.calls[-1].partner_bids()
            if factory is not None:
                return factory(self)
        return self.pair_state.system.get_position_calls(self)

    def make_call(self, details):
        self.contract.validate_call(details.call, self.direction)
        if details.call != PASS and not self._role_assigned:
            self._take_role()
        self.calls.append(details)
        self.pair_state.update_properties(details)
        if self.update_until_stable(details):
            self.bidding_state.update_from_first_bid()
        self.pair_state.update_last_shown_suit(details.call, details.show_hand())

    def _take_role(self):
        if self.role is Role.OPENER:
            self._assign_role(Role.OPENER)
            self.partner._assign_role(Role.RESPONDER)
            self.lho.role = self.rho.role = Role.OVERCALLER
        elif self.role is Role.OVERCALLER:
            self._assign_role(Role.OVERCALLER)
            self.partner._assign_role(Role.ADVANCER)

    def _assign_role(self, role):
        self.role = role
        self._role_assigned = True
        self._role_offset = len(self.calls)

    def update_until_stable(self, details):
        """Applies what a call shows until nothing changes. True if anything did."""
        changed = False
        for _ in range(1000):
            changed |= details.prune_rules(self)
            summary = self.public_summary.copy()
            summary.combine(details.show_hand(), CombineRule.MERGE)
            if summary == self.public_summary:
                return changed
            changed = True
            self.pair_state.update_shown_suits(details.call, self, summary)
            self.public_summary = summary
        return False  # C# gives up in the same way.
