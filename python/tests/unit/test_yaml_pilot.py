"""The YAML pilot bids like the Python rules, for the hands it covers."""

import random

import pytest

pytest.importorskip("yaml")

from bridgit.api import bidding_state
from bridgit.model import DECK, PASS, Bid, Direction, Game, Hand, Strain, Suit
from bridgit.systems import two_over_one, yaml_pilot
from bridgit.systems.yaml_pilot.conditions import parse_condition
from bridgit.systems.yaml_pilot.rule_book import RuleBook


def _bid(hands, system):
    """(call, notes, what it shows) of North and South; East and West only pass."""
    game = Game()
    game.deal.update(hands)
    state = bidding_state(game, system=system)
    result = []
    while not state.contract.auction_complete:
        ps = state.next_to_act
        if not ps.has_hand:
            state.make_call(PASS)
            continue
        choices = state.choices()
        details = choices.best_call or choices.pass_call()
        notes = [str(a) for a in details.annotations]
        state.make_choice(details)
        result.append((str(details.call), notes, ps.public_summary))
    return result


def _in_scope(south):
    """No transfer and no slam values. A 4-card major next to a 5-card one is Stayman."""
    counts = south.counts_by_suit()
    majors = sorted((counts[Suit.HEARTS], counts[Suit.SPADES]))
    points = south.high_card_points() + south.length_points()
    if points > 15 or majors[1] > 5:
        return False
    if points < 8:
        return majors[1] < 5 and max(counts.values()) < 6
    return majors[1] < 5 or majors[0] == 4


def _one_notrump_deals(count):
    rng = random.Random("yaml pilot")
    while count:
        cards = rng.sample(DECK, 26)
        north, south = Hand(cards[:13]), Hand(cards[13:])
        if north.is_balanced and 15 <= north.high_card_points() <= 17 and _in_scope(south):
            yield {Direction.N: north, Direction.S: south}
            count -= 1


# Python's general competitive rules go on over these; the pilot has no such rules.
_PYTHON_GOES_ON = {
    ("1NT-2C-2D-2NT-3NT-Pass", "1NT-2C-2D-2NT-3NT-4D-Pass"),
    ("1NT-2C-2H-3NT-4S-Pass", "1NT-2C-2H-3NT-4S-5C-Pass"),
}


def test_same_auctions_as_the_python_rules():
    auctions = set()
    for hands in _one_notrump_deals(3000):
        expected = _bid(hands, two_over_one.SYSTEM)
        actual = _bid(hands, yaml_pilot.SYSTEM)
        auction = "-".join(call for call, _, _ in actual)
        auctions.add(auction)
        if (auction, "-".join(call for call, _, _ in expected)) not in _PYTHON_GOES_ON:
            assert actual == expected, f"{hands[Direction.N]} {hands[Direction.S]}"
    assert len(auctions) > 30


@pytest.mark.parametrize("text, description", [
    ("hcp 15-17", "15–17 HCP"),
    ("points 8+", "8+ points"),
    ("dummy points 8-9", "8–9 dummy points"),
    ("hearts 4", "4 ♥"),
    ("spades  0-3", "0–3 ♠"),
    ("hearts >= spades", "♥ longer or equal to ♠"),
    ("spades > hearts", "♠ longer than ♥"),
    ("pair hearts 8+", "8+ pair ♥"),
    ("not flat", "not flat"),
])
def test_condition(text, description):
    [constraint] = parse_condition(text)
    assert constraint.describe(Bid(2, Strain.HEARTS), None) == description


@pytest.mark.parametrize("text", [
    "", "hearts", "herts 4", "points 9-8", "hearts 14", "pair hearts 8", "hearts > hearts",
    "points 8+ & ", "points 8+ or flat",
])
def test_bad_condition(text):
    with pytest.raises(ValueError):
        parse_condition(text)


def _record(**fields):
    return {"Id": "1NT", "Parent": None, "Priority": 10, "Condition": None, "Bid": "1NT"} | fields


@pytest.mark.parametrize("records, message", [
    ([_record(), _record()], "both have priority"),
    ([_record(Id="1N")], "the Id must be 1NT"),
    ([_record(Id="1NT-2C", Parent="1NT", Bid="2C")], "No record has the Id"),
    ([_record(Conditon="flat")], "unknown fields"),
    ([_record(Condition="flet")], "1NT: can not read"),
    ([_record(Announce="a"), _record(Priority=20, Announce="b")], "two values"),
    ([_record(Id="8NT", Bid="8NT")], "is not a call"),
])
def test_bad_records(records, message):
    with pytest.raises(ValueError, match=message):
        RuleBook(records)


def test_two_records_run_together(tmp_path):
    path = tmp_path / "rules.yaml"
    path.write_text("- Id: 1NT\n  Bid: 1NT\n\n  Id: 1NT\n  Bid: 1NT\n")
    with pytest.raises(ValueError, match="twice in one record"):
        RuleBook.load(path)
