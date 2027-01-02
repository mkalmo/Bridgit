"""Answers to 1NT and 2NT, and responder after an overcall, in recorded auctions. They reach every
rule and point range; the start of the auction is forced, to reach the rare ones."""

import gzip
import json
from pathlib import Path

import pytest

from bridgit.api import bidding_state, suggest_bid
from bridgit.model import PASS, Direction, Game, Suit, parse_call
from bridgit.systems import two_over_one
from bridgit.systems.two_over_one import rebids
from csharp_rules import csharp_rules

SYSTEM = "2-over-1"


def _read(name):
    with gzip.open(Path(__file__).parent / "data" / name, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def _step(state, forced):
    ps = state.next_to_act
    choices = state.choices()
    descriptions = None
    if forced is not None:
        if forced in choices:
            descriptions = choices[forced].descriptions()
        state.make_call(forced)
    elif not ps.has_hand:
        state.make_call(PASS)
    else:
        details = choices.best_call or choices.pass_call()
        descriptions = details.descriptions()
        state.make_choice(details)
    details = ps.calls[-1]
    return {
        "call": str(details.call),
        "annotations": [str(a) for a in details.annotations],
        "descriptions": descriptions,
        "public": {str(d): state.positions[d].public_summary.to_dict() for d in Direction},
    }


def _check_same(record):
    state = bidding_state(Game.from_deal(record["deal"], "None"), system=two_over_one.SYSTEM)
    start = [parse_call(call) for call in record["start"].split()]
    steps = []
    while not state.contract.auction_complete:
        steps.append(_step(state, start.pop(0) if start else None))
    # As JSON, where tuples are lists.
    assert json.loads(json.dumps(steps)) == json.loads(json.dumps(record["calls"]))


@csharp_rules()  # The data is older than the corrections.
@pytest.mark.parametrize("record", _read("notrump.jsonl.gz"), ids=lambda r: r["start"])
def test_notrump_same_as_before(record):
    _check_same(record)


@pytest.mark.parametrize("record", _read("responder_overcalled.jsonl.gz"), ids=lambda r: r["start"])
def test_responder_overcalled_same_as_before(record):
    _check_same(record)


NEW_SUIT = rebids.responder_changed_suits
MAJOR, MINOR = rebids.responder_raised_major, rebids.responder_raised_minor


@pytest.mark.parametrize("auction, call, forcing, trump, answers", [
    ("1C 1D", "1H", True, None, NEW_SUIT),
    ("1C 1D", "1S", True, None, NEW_SUIT),
    ("Pass Pass 1C 1D", "1S", False, None, NEW_SUIT),
    ("1C 1H", "1S", False, None, None),  # As in C#.
    ("1C 1H", "2D", True, None, NEW_SUIT),
    ("1S 2H", "3D", True, None, NEW_SUIT),
    ("Pass Pass 1S 2H", "3C", False, None, NEW_SUIT),
    ("1C 1H", "X", False, None, None),
    ("1C 1H", "2S", False, None, None),
    ("1C 1H", "1NT", False, None, rebids.responder_bid_notrump),
    ("1C 1H", "Pass", False, None, rebids.responder_passed_in_competition),
    ("1D 1H", "2D", False, Suit.DIAMONDS, MINOR),
    ("1D 1H", "3D", False, Suit.DIAMONDS, MINOR),
    ("1D 1H", "2H", True, Suit.DIAMONDS, MINOR),
    ("1S 2C", "2S", False, Suit.SPADES, MAJOR),
    ("1S 2C", "3S", False, Suit.SPADES, MAJOR),
    ("Pass Pass 1S 2C", "3C", True, Suit.SPADES, MAJOR),
])
def test_what_responder_sets_up_over_an_overcall(auction, call, forcing, trump, answers):
    """Auctions rarely show these."""
    game = Game()
    game.auction.parse(auction)
    details = bidding_state(game, system=two_over_one.SYSTEM).choices()[parse_call(call)]
    properties = details.properties
    assert details.partner_bids() is answers
    shown = properties and (properties.forcing_1_round, properties.trump_suit)
    assert (shown or (False, None)) == (forcing, trump)


@pytest.mark.parametrize("auction, general", [
    ("1C 1H", False),
    ("1C 5D", False),
    ("1C 6H", False),
    ("1C 7S", False),
    ("1C 2C", True),
    ("1C 1NT", True),
])
def test_general_bidding_over_some_overcalls(auction, general):
    game = Game()
    game.auction.parse(auction)
    choices = bidding_state(game, system=two_over_one.SYSTEM).choices()
    answers = choices[parse_call("Pass")].partner_bids()
    assert (answers is not rebids.responder_passed_in_competition) == general


@pytest.mark.parametrize("hand, call", [
    ("Q4.K73.AQJ85.J92", "2D"),  # The longer; C# passes.
    ("Q4.AQJ85.K732.J9", "2H"),
    ("Q4.KQ73.AQJ85.92", "2D"),
    ("4.KQ732.AQJ85.92", "2H"),
    ("Q4.KQ73.AQJ8.J92", "2D"),
    ("Q4.KQ73.AQJ.J952", "2H"),
])
def test_new_suit_after_an_overcall(hand, call):
    assert suggest_bid(f"N:- - {hand} -", "None", "1S 2C", SYSTEM) == call


@pytest.mark.parametrize("south, calls", [
    ("A832.KJ94.A6.AQ7", "1NT 2C 2D 4C 4H 6NT Pass"),  # 18 points; C# passes 2D.
    ("A832.KJ94.A6.J76", "1NT 2C 2D 3NT Pass"),
    ("AJ832.KJ94.A6.AQ", "1NT 2C 2D 3S 4S 4NT 5S 6S Pass"),  # A 5-card major comes first.
])
def test_strong_hand_after_stayman_and_2d(south, calls):
    game = Game.from_deal(f"N:KQ4.A53.KQ72.K85 - {south} -", "None")
    state = bidding_state(game, system=two_over_one.SYSTEM)
    steps = []
    while not state.contract.auction_complete:
        steps.append(_step(state, None)["call"])
    assert steps[::2] == calls.split()
