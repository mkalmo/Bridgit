"""LC Standard 2/1 (LCStandard.cs)."""

from bridgit.engine import PositionCalls, Role

from . import compete, opening, overcalls


class TwoOverOne:
    """The calls of a seat whose partner's last call set up nothing special."""

    def get_position_calls(self, ps):
        if ps.role is Role.OPENER and ps.role_round == 1:
            return opening.position_calls(ps)
        if ps.role is Role.OVERCALLER and ps.role_round == 1:
            return overcalls.position_calls(ps)
        return PositionCalls(ps).add_rules(compete.comp_bids)


SYSTEM = TwoOverOne()
