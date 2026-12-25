"""The YAML pilot bids like the Python rules, for the hands it covers."""

import random
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

from bridgit.api import bidding_state
from bridgit.model import DECK, PASS, Bid, Direction, Game, Hand, Strain, Suit, parse_call
from bridgit.systems import two_over_one, yaml_pilot
from bridgit.systems.yaml_pilot.conditions import parse_condition
from bridgit.systems.yaml_pilot.rule_book import RuleBook


def _bid(hands, system, start=""):
    """(call, notes, what it shows) of North and South; East and West only pass.

    The calls of start are made whatever the hands.
    """
    start = [parse_call(call) for call in start.split()]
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
        if start:
            details = choices[start.pop(0)]
        else:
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


def _limit_raise_deals(count):
    """Opener has a 5-card major that Python opens and raises to 3."""
    rng = random.Random("limit raise")
    while count:
        cards = rng.sample(DECK, 26)
        north, south = Hand(cards[:13]), Hand(cards[13:])
        lengths = north.counts_by_suit()
        major = max(Suit.HEARTS, Suit.SPADES, key=lengths.get)
        # Strong openers, so that some of them ask for key cards.
        if lengths[major] < 5 or north.high_card_points() < 17:
            continue
        if south.counts_by_suit()[major] < 4 or not 7 <= south.high_card_points() <= 13:
            continue
        hands = {Direction.N: north, Direction.S: south}
        calls = [call for call, _, _ in _bid(hands, two_over_one.SYSTEM)]
        if calls[:2] in (["1H", "3H"], ["1S", "3S"]):
            yield hands
            count -= 1


def test_limit_raise_like_the_python_rules():
    blackwood = 0
    for hands in _limit_raise_deals(400):
        actual = _bid(hands, yaml_pilot.SYSTEM)
        assert actual == _bid(hands, two_over_one.SYSTEM), f"{hands[Direction.N]} {hands[Direction.S]}"
        blackwood += actual[2][0] == "4NT"
    assert blackwood > 20


def _any_deals(count, seed):
    """Every other opener is very strong, for the grand slam records."""
    rng = random.Random(seed)
    while count:
        cards = rng.sample(DECK, 26)
        north, south = Hand(cards[:13]), Hand(cards[13:])
        if count % 2 or north.high_card_points() >= 20:
            yield {Direction.N: north, Direction.S: south}
            count -= 1


@pytest.mark.parametrize("start", ["1H 3H 4NT", "1S 3S 4NT"])
def test_blackwood_like_the_python_rules(start):
    """Hands that would not bid 4NT themselves, to reach every record of the tables."""
    auctions = set()
    for hands in _any_deals(1500, start):
        actual = _bid(hands, yaml_pilot.SYSTEM, start)
        assert actual == _bid(hands, two_over_one.SYSTEM, start), (
            f"{hands[Direction.N]} {hands[Direction.S]}"
        )
        auctions.add(tuple(call for call, _, _ in actual))
    assert len(auctions) > 20


@pytest.mark.parametrize("suit", ["clubs", "diamonds"])
def test_blackwood_works_for_any_agreed_suit(suit):
    """The same tables after a raise the pilot files do not have."""
    letter = suit[0].upper()
    one, three = f"1{letter}", f"3{letter}"
    slam = Path(yaml_pilot.__file__).with_name("slam.yaml").read_text("utf-8")
    system = RuleBook([
        _record(Id=one, Bid=one, Condition=f"points 12-21 & {suit} 3-10"),
        _record(Id=f"{one}-{three}", Parent=one, Bid=three, Trump=suit,
                Condition=f"points 11-12 & {suit} 5 & hearts 0-3 & spades 0-3"),
        _record(Id=f"{one}-{three}-4NT", Parent=f"{one}-{three}", Bid="4NT",
                Condition="pair trump points 32+", Answers="blackwood"),
        *yaml.safe_load(slam),
    ])
    start = f"{one} {three} 4NT"
    for hands in _any_deals(500, start):
        actual, expected = (
            [call for call, _, _ in _bid(hands, rules, start)]
            for rules in (system, two_over_one.SYSTEM)
        )
        assert actual == expected, f"{hands[Direction.N]} {hands[Direction.S]}"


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
    ("pair points 25-31", "25–31 pair points"),
    ("kings 0 or 4", "0 or 4 Kings"),
    ("trumps 4+", "4+ ♠"),
    ("pair trumps 9+", "9+ pair ♠"),
    ("pair trump points 32+", "32+ pair points"),
    ("key cards 1 or 4", "1 or 4 key cards"),
    ("key cards 2 or 5 without queen", "2 or 5 key cards no queen"),
    ("pair key cards 0-3", "0 or 1 or 2 or 3 key cards"),
    ("pair key cards 5 with queen", "5 key cards and queen"),
])
def test_condition(text, description):
    [constraint] = parse_condition(text, trump=Suit.SPADES)
    assert constraint.describe(Bid(2, Strain.HEARTS), None) == description


@pytest.mark.parametrize("text", [
    "", "hearts", "herts 4", "points 9-8", "hearts 14", "pair hearts 8", "hearts > hearts",
    "points 8+ & ", "points 8+ or flat", "kings 5", "kings 1 with queen",
    # No suit is agreed.
    "trumps 4+", "pair trump points 32+", "key cards 1 or 4", "contract in trumps",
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
    ([_record(Trump="majors")], "Trump must be one of"),
    ([_record(Answers="blackwod")], "These Answers have no records: .'blackwod'"),
    ([_record(Answers="t"), _record(Id="t-2C", Parent="t", Bid="2C"),
      _record(Id="1NT-2D", Parent="1NT", Bid="2D")], "both Answers and records of its own"),
    ([_record(Answers="t"), _record(Id="t-5 trumps", Parent="t", Bid="5 trumps")],
     "t-5 trumps: '5 trumps' needs an agreed suit"),
    ([_record(Answers="t"), _record(Id="t-2C", Parent="t", Bid="2C", Condition="trumps 4+")],
     "t-2C: 'trumps 4.' needs an agreed suit"),
])
def test_bad_records(records, message):
    with pytest.raises(ValueError, match=message):
        RuleBook(records)


def test_two_records_run_together(tmp_path):
    path = tmp_path / "rules.yaml"
    path.write_text("- Id: 1NT\n  Bid: 1NT\n\n  Id: 1NT\n  Bid: 1NT\n")
    with pytest.raises(ValueError, match="twice in one record"):
        RuleBook.load(path)
