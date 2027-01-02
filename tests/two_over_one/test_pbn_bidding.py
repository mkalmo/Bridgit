"""The bidding checks of the C# tests: for every call of a PBN auction by a known
hand, the system suggests that call."""

from functools import cache
from pathlib import Path

import pytest

from csharp_rules import csharp_rules
from bridgit.api import suggest_call
from bridgit.model import Game, load_games

TESTS = Path(__file__).parents[1] / "data" / "pbn"
ACTIVE = sorted(TESTS.glob("TwoOverOneGameForce/*.pbn"))
NEW = sorted(TESTS.glob("LCStandard/New/*.pbn"))
NEW_FAILURES = Path(__file__).parent / "data" / "new_failures.txt"


@cache
def checks(path):
    """(label, suggested call, expected call) for one file."""
    result = []
    for n, game in enumerate(load_games(path), 1):
        direction = game.dealer
        replay = Game()
        replay.deal, replay.dealer, replay.vulnerable = game.deal, game.dealer, game.vulnerable
        replay.bid_system_ns = game.bid_system_ns or "2-over-1"
        replay.bid_system_ew = game.bid_system_ew or "2-over-1"
        for i, call in enumerate(game.auction.calls, 1):
            if game.deal[direction] is not None:
                label = f"{path.name}#{n} call {i}"
                result.append((label, str(suggest_call(replay).call), str(call)))
            replay.auction.add(call)
            direction = direction.lho
    return result


def failures(path):
    return [f"{label}: {got} instead of {wanted}" for label, got, wanted in checks(path)
            if got != wanted]


@pytest.mark.parametrize("path", ACTIVE, ids=lambda p: p.name)
def test_active_file(path):
    assert failures(path) == []


def test_all_active_checks_ran():
    assert sum(len(checks(path)) for path in ACTIVE) == 628


@pytest.mark.slow
def test_new_set_fails_only_the_known_checks():
    assert sum(len(checks(path)) for path in NEW) > 4000
    wanted = NEW_FAILURES.read_text("utf-8").splitlines()
    checks.cache_clear()
    with csharp_rules():
        found = [f for path in NEW for f in failures(path)]
    checks.cache_clear()
    assert sorted(found) == sorted(wanted)
