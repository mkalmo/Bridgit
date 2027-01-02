"""Rannaruutu, a strong club system. spec/rannaruutu.md defines it."""

from bridgit.engine import PositionCalls, Role
from bridgit.model import PASS

from . import advances, compete, defence, fallback, interference, opening


class Rannaruutu:
    """The calls of a seat whose partner's last call set up nothing special."""

    def get_position_calls(self, ps):
        if ps.role is Role.OPENER and ps.role_round == 1:
            return opening.position_calls(ps)
        if ps.role is Role.OVERCALLER and all(details.call == PASS for details in ps.calls):
            rules = defence.first_bid
        elif ps.role is Role.RESPONDER and ps.role_round == 1:
            rules = interference.first_bid
        elif _partner_doubled_and_they_bid(ps):
            rules = advances.over_their_bid
        elif _partner_passed_over_their_bid(ps):
            rules = advances.strong_doubler
        elif compete.opponents_have_bid(ps):
            rules = compete.contested
        else:
            rules = fallback.natural_bids
        return PositionCalls(ps).add_rules(rules)


def _partner_doubled_and_they_bid(ps):
    return (
        ps.rho.bid is not None
        and all(details.call == PASS for details in ps.calls)
        and advances.doubled_for_takeout(ps.partner)
    )


def _partner_passed_over_their_bid(ps):
    """After this hand's takeout double."""
    return (
        ps.lho.bid is not None
        and ps.partner.passed
        and ps.is_opponents_contract
        and advances.doubled_for_takeout(ps)
    )


SYSTEM = Rannaruutu()
