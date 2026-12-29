"""Rannaruutu, a strong club system. Rannaruutu.md defines it."""

from bridgit.engine import PositionCalls, Role
from bridgit.model import PASS

from . import compete, defence, fallback, interference, opening


class Rannaruutu:
    """The calls of a seat whose partner's last call set up nothing special."""

    def get_position_calls(self, ps):
        if ps.role is Role.OPENER and ps.role_round == 1:
            return opening.position_calls(ps)
        if ps.role is Role.OVERCALLER and all(details.call == PASS for details in ps.calls):
            rules = defence.first_bid
        elif ps.role is Role.RESPONDER and ps.role_round == 1:
            rules = interference.first_bid
        elif compete.opponents_have_bid(ps):
            rules = compete.contested
        else:
            rules = fallback.natural_bids
        return PositionCalls(ps).add_rules(rules)


SYSTEM = Rannaruutu()
