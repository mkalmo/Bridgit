"""Choosing the bidding system by name."""

import sys
from types import SimpleNamespace

import pytest

from bridgit import systems
from bridgit.api import bid_deal, bidding_state, suggest_bid
from bridgit.engine import PositionCalls
from bridgit.model import Game
from bridgit.systems import NAMES, load_system, rannaruutu, two_over_one

DEAL = "N:872.KQJ95.AK.952 - - -"
WEAK_TWO = "N:KQJ985.72.954.62 - - -"


class _AlwaysPass:
    def get_position_calls(self, ps):
        return PositionCalls(ps)


@pytest.fixture
def silent(monkeypatch):
    """A second system, named Silent."""
    system = _AlwaysPass()
    monkeypatch.setitem(systems._MODULES, "Silent", "silent")
    monkeypatch.setitem(sys.modules, "bridgit.systems.silent", SimpleNamespace(SYSTEM=system))
    return system


def _game(ns=None, ew=None):
    game = Game.from_deal(DEAL, "None")
    game.bid_system_ns, game.bid_system_ew = ns, ew
    return game


def _system(game):
    [system] = {ps.pair_state.system for ps in bidding_state(game).positions.values()}
    return system


@pytest.mark.parametrize("name", NAMES)
def test_every_name_loads(name):
    assert load_system(name).get_position_calls


@pytest.mark.parametrize("ns, ew", [
    (None, None), ("", ""), ("Rannaruutu", "Rannaruutu"), ("Rannaruutu", None), (None, "Rannaruutu"),
])
def test_the_default_is_rannaruutu(ns, ew):
    assert _system(_game(ns, ew)) is rannaruutu.SYSTEM


def test_two_over_one_by_name():
    assert _system(_game("2-over-1", "2-over-1")) is two_over_one.SYSTEM


def test_the_tags_choose_the_system(silent):
    assert _system(_game("Silent", "Silent")) is silent


@pytest.mark.parametrize("ns, ew", [
    ("Silent", "2-over-1"), ("Silent", None), (None, "Silent"),
])
def test_two_different_systems_are_an_error(silent, ns, ew):
    with pytest.raises(ValueError, match="same system"):
        bid_deal(_game(ns, ew))


@pytest.mark.parametrize("ns, ew", [("Acol", "Acol"), ("Acol", None), (None, "Acol")])
def test_an_unknown_system_is_an_error(ns, ew):
    with pytest.raises(ValueError, match="Unknown bidding system Acol"):
        bidding_state(_game(ns, ew))


def test_suggest_bid_takes_a_name(silent):
    assert suggest_bid(WEAK_TWO, "None") == "2S"
    assert suggest_bid(WEAK_TWO, "None", system="Silent") == "Pass"
