"""Choosing the bidding system by name."""

import subprocess
import sys

import pytest

from bridgit.api import bid_deal, bidding_state, suggest_bid
from bridgit.model import Game
from bridgit.systems import NAMES, load_system, two_over_one, yaml_pilot

# The pilot has no rule for a weak two, so there North passes.
DEAL = "N:872.KQJ95.AK.952 - - -"
WEAK_TWO = "N:KQJ985.72.954.62 - - -"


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
    (None, None), ("", ""), ("LC-Basic", "LC-Basic"), ("LC-Basic", None), (None, "LC-Basic"),
])
def test_the_default_is_two_over_one(ns, ew):
    assert _system(_game(ns, ew)) is two_over_one.SYSTEM


def test_the_tags_choose_the_system():
    assert _system(_game("yaml-pilot", "yaml-pilot")) is yaml_pilot.SYSTEM


@pytest.mark.parametrize("ns, ew", [
    ("yaml-pilot", "LC-Basic"), ("yaml-pilot", None), (None, "yaml-pilot"),
])
def test_two_different_systems_are_an_error(ns, ew):
    with pytest.raises(ValueError, match="same system"):
        bid_deal(_game(ns, ew))


@pytest.mark.parametrize("ns, ew", [("Acol", "Acol"), ("Acol", None), (None, "Acol")])
def test_an_unknown_system_is_an_error(ns, ew):
    with pytest.raises(ValueError, match="Unknown bidding system Acol"):
        bidding_state(_game(ns, ew))


def test_suggest_bid_takes_a_name():
    assert suggest_bid(WEAK_TWO, "None") == "2S"
    assert suggest_bid(WEAK_TWO, "None", system="yaml-pilot") == "Pass"


def test_a_system_is_loaded_only_when_asked_for():
    code = ("import sys, bridgit.api; from bridgit.model import Game;"
            "bridgit.api.bidding_state(Game()).choices();"
            "sys.exit('bridgit.systems.yaml_pilot' in sys.modules)")
    assert subprocess.run([sys.executable, "-c", code], env={"PYTHONPATH": ":".join(sys.path)},
                          check=False).returncode == 0
