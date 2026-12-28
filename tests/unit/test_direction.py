import pytest

from bridgit.model import Direction, Pair

N, E, S, W = Direction


@pytest.mark.parametrize("direction, lho, partner, rho, pair", [
    (N, E, S, W, Pair.NS),
    (E, S, W, N, Pair.EW),
    (S, W, N, E, Pair.NS),
    (W, N, E, S, Pair.EW),
])
def test_relations(direction, lho, partner, rho, pair):
    assert (direction.lho, direction.partner, direction.rho, direction.pair) == (lho, partner, rho, pair)
