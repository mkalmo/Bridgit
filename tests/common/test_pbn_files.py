"""Every PBN file of the C# tests reads the same as in C#."""

from pathlib import Path

import pytest

import reference_data
from bridgit.model import FormatError, format_game, load_games, parse_game

TESTS = Path(__file__).parents[1] / "data" / "pbn"
FILES = sorted(TESTS.glob("*/*.pbn")) + sorted(TESTS.glob("LCStandard/*/*.pbn"))
GAMES = reference_data.read(Path(__file__).parent / "data" / "games.jsonl.gz")


# Three SAYC files that C# can not load either: the deal does not start with the dealer.
REJECTED = {g["file"] for g in GAMES if "error" in g}


def name(path):
    return f"{path.parent.name}/{path.name}"


def read(game):
    return {
        "event": game.event,
        "board": game.board,
        "deal": game.deal.to_pbn(game.dealer),
        "vulnerable": str(game.vulnerable),
        "auction": " ".join(map(str, game.auction.calls)),
    }


@pytest.mark.parametrize("path", FILES, ids=name)
def test_file_reads_as_in_csharp(path):
    if name(path) in REJECTED:
        with pytest.raises(FormatError):
            load_games(path)
        return
    wanted = [{k: v for k, v in g.items() if k != "file"} for g in GAMES if g["file"] == name(path)]
    assert [read(game) for game in load_games(path)] == wanted


def test_all_files_are_covered():
    assert FILES
    assert {g["file"] for g in GAMES} <= {name(path) for path in FILES}


@pytest.mark.parametrize("path", [p for p in FILES if name(p) not in REJECTED], ids=name)
def test_games_survive_writing_and_reading(path):
    for game in load_games(path):
        # A missing event is written as [Event ""], so it comes back empty, as in C#.
        assert read(parse_game(format_game(game))) == read(game) | {"event": game.event or ""}
