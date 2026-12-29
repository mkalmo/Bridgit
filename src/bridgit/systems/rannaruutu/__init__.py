"""Rannaruutu, a strong club system. Rannaruutu.md defines it."""

from bridgit.engine import PositionCalls, Role

from . import fallback, opening


class Rannaruutu:
    """The calls of a seat whose partner's last call set up nothing special."""

    def get_position_calls(self, ps):
        if ps.role is Role.OPENER and ps.role_round == 1:
            return opening.position_calls(ps)
        return PositionCalls(ps).add_rules(fallback.natural_bids)


SYSTEM = Rannaruutu()
