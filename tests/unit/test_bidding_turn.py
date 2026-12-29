import json

import pytest

from bridgit.api import bid_deal, bidding_turn, full_auction
from bridgit.model import AuctionError, FormatError, Game
from bridgit.notes import summarize
from bridgit.systems import NAMES

DEAL = "N:AQ32.K432.A2.K32 K4.Q875.K985.876 J865.AJ6.QJ7.A54 T97.T9.T643.QJT9"


def option(turn, call):
    return next(o for o in turn["options"] if o["call"] == call)


def test_the_example_in_api_md():
    turn = bidding_turn(DEAL, "None", ["1NT", "Pass"], "2-over-1")
    assert turn["auction"] == [
        {"seat": "N", "call": "1NT", "notes": [
            {"type": "announce", "text": "15 to 17"},
            {"type": "meaning", "text": "15–17 HCP, balanced"},
        ]},
        {"seat": "E", "call": "Pass", "notes": [{"type": "meaning", "text": "0–17 points"}]},
    ]
    assert (turn["turn"], turn["finished"], turn["recommended"]) == ("S", False, "3NT")
    assert option(turn, "2D")["notes"] == [
        {"type": "announce", "text": "Transfer to ♥"},
        {"type": "convention", "text": "Jacoby Transfer"},
        {"type": "meaning", "text": "5+ ♥", "alternatives": [
            "0–7 points, 5+ ♥, ♥ better than ♠",
            "8–9 points, 5+ ♥, 0–5 ♠",
            "10+ points, 5+ ♥, 0–4 ♠",
        ]},
    ]
    calls = [o["call"] for o in turn["options"]]
    assert calls[:3] == ["Pass", "2C", "2D"]


@pytest.mark.parametrize("system", NAMES)
def test_following_the_recommendation_bids_the_deal(system):
    game = Game.from_deal(DEAL, "None")
    game.bid_system_ns = game.bid_system_ew = system
    wanted = [str(details.call) for details in bid_deal(game)]
    auction = []
    while not (turn := bidding_turn(DEAL, auction=auction, system=system))["finished"]:
        json.dumps(turn)
        calls = [o["call"] for o in turn["options"]]
        assert "Pass" in calls and turn["recommended"] in calls
        auction.append(turn["recommended"])
    assert auction == wanted
    assert [made["call"] for made in turn["auction"]] == wanted
    assert (turn["turn"], turn["options"], turn["recommended"]) == (None, [], None)
    assert full_auction(DEAL, system=system) == turn["auction"]


def test_a_call_the_system_does_not_know():
    turn = bidding_turn(DEAL, auction=["1NT", "Pass", "7C"])
    assert turn["auction"][-1] == {"seat": "S", "call": "7C", "notes": []}
    assert turn["turn"] == "W"


def test_options_do_not_depend_on_the_hand():
    unknown = bidding_turn("N:- - - -", auction=["1NT", "Pass"])
    known = bidding_turn(DEAL, auction=["1NT", "Pass"])
    assert unknown["recommended"] is None
    assert unknown["options"] == known["options"]


@pytest.mark.parametrize("arguments, error", [
    ({"deal": "N:nonsense"}, FormatError),
    ({"auction": ["1Z"]}, FormatError),
    ({"auction": ["1NT", "1C"]}, AuctionError),
    ({"auction": ["Pass"] * 5}, AuctionError),
    ({"system": "Acol"}, ValueError),
])
def test_errors(arguments, error):
    with pytest.raises(error):
        bidding_turn(**{"deal": DEAL} | arguments)


@pytest.mark.parametrize("alternatives, summary", [
    ([["18+ HCP"], ["17 HCP", "not balanced"]], "17+ HCP"),
    ([["8+ HCP", "4 ♥"], ["8+ HCP", "4 ♠"]], "8+ HCP"),
    ([["13 ♣"], ["12 ♣", "2 Aces"]], "12–13 ♣"),
    ([["0–7 points"], ["8+ points"]], ""),
    ([["8+ HCP"], ["8+ points"]], ""),
    ([["3+ ♠", "0–4 ♠", "balanced"], ["5 ♠", "balanced"]], "3–5 ♠, balanced"),
])
def test_summary(alternatives, summary):
    assert summarize(alternatives) == summary
