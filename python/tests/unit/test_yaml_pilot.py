"""The YAML pilot bids like the Python rules, for the hands it covers."""

import random

import pytest

from bridgit.api import bidding_state
from bridgit.engine import PositionCalls, shows
from bridgit.model import DECK, PASS, Bid, Direction, Game, Hand, Strain, Suit, parse_call
from bridgit.systems import two_over_one, yaml_pilot
from bridgit.systems.yaml_rules.conditions import parse_condition
from bridgit.systems.yaml_rules.rule_book import RuleBook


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


def _minor_raise_deals(count):
    rng = random.Random("minor raise")
    raises = [["1C", "2C"], ["1C", "3C"], ["1D", "2D"], ["1D", "3D"]]
    while count:
        cards = rng.sample(DECK, 26)
        north, south = Hand(cards[:13]), Hand(cards[13:])
        lengths = south.counts_by_suit()
        # What the raise needs, to save time.
        if max(lengths[Suit.HEARTS], lengths[Suit.SPADES]) > 3 or south.high_card_points() < 5:
            continue
        if 5 not in (lengths[Suit.CLUBS], lengths[Suit.DIAMONDS]) or north.high_card_points() < 11:
            continue
        hands = {Direction.N: north, Direction.S: south}
        if [call for call, _, _ in _bid(hands, two_over_one.SYSTEM)][:2] in raises:
            yield hands
            count -= 1


def test_minor_raise_like_the_python_rules():
    for hands in _minor_raise_deals(300):
        assert _bid(hands, yaml_pilot.SYSTEM) == _bid(hands, two_over_one.SYSTEM), (
            f"{hands[Direction.N]} {hands[Direction.S]}"
        )


def _any_deals(count, seed):
    """Every other opener is very strong, for the slam records."""
    rng = random.Random(seed)
    while count:
        cards = rng.sample(DECK, 26)
        north, south = Hand(cards[:13]), Hand(cards[13:])
        if count % 2 or north.high_card_points() >= 20:
            yield {Direction.N: north, Direction.S: south}
            count -= 1


@pytest.mark.parametrize("start, different", [
    ("1C 3C 4NT", 15),
    ("1D 3D 4NT", 15),
    ("1H 3H 4NT", 15),
    ("1S 3S 4NT", 15),
    ("1C 2C", 20),
    ("1D 2D", 20),
    ("1C 3C", 15),
    ("1H 3H 4H", 5),
    ("1S 3S 4S", 5),
])
def test_shared_tables_like_the_python_rules(start, different):
    """Hands that would not bid like this themselves, to reach more of the tables."""
    auctions = set()
    for hands in _any_deals(800, start):
        actual = _bid(hands, yaml_pilot.SYSTEM, start)
        assert actual == _bid(hands, two_over_one.SYSTEM, start), (
            f"{hands[Direction.N]} {hands[Direction.S]}"
        )
        auctions.add(tuple(call for call, _, _ in actual))
    assert len(auctions) > different


def _bid_against(hands, system, start):
    """As _bid, but start has the calls of all four seats and all are compared."""
    start = [parse_call(call) for call in start.split()]
    game = Game()
    game.deal.update(hands)
    state = bidding_state(game, system=system)
    result = []
    while not state.contract.auction_complete:
        ps = state.next_to_act
        if start or not ps.has_hand:
            state.make_call(start.pop(0) if start else PASS)
        else:
            choices = state.choices()
            state.make_choice(choices.best_call or choices.pass_call())
        details = ps.calls[-1]
        notes = [str(a) for a in details.annotations]
        result.append((str(details.call), notes, ps.public_summary))
    return result


@pytest.mark.parametrize("start", [
    "1C Pass 2C 2H",
    "1C Pass 3C 3S",
    "1D Pass 2D 3C",
    "1D Pass 3D 3H",
    "1H Pass 3H 3S",
    "1S Pass 3S 4H",
    "1C Pass 2C 2S Pass Pass",
    "1C Pass 2C 2S X",
    "1C Pass 3C Pass 4NT 5D",
    "1H Pass 3H Pass 4NT 5C",
    "1NT 2H",
    "1NT 3D",
])
def test_overcalled_like_the_python_rules(start):
    for hands in _any_deals(400, start):
        actual = _bid_against(hands, yaml_pilot.SYSTEM, start)
        assert actual == _bid_against(hands, two_over_one.SYSTEM, start), (
            f"{hands[Direction.N]} {hands[Direction.S]}"
        )


@pytest.mark.parametrize("opening", ["1C", "1D", "1H", "1S"])
def test_overcalls_like_the_python_rules(opening):
    overcalls = set()
    rng = random.Random(opening)
    for _ in range(1500):
        hands = {Direction.E: Hand(rng.sample(DECK, 13))}
        expected = _bid_against(hands, two_over_one.SYSTEM, opening)[1]
        if expected[0] not in ("X", "1NT"):  # The pilot does not have these.
            actual = _bid_against(hands, yaml_pilot.SYSTEM, opening)[1]
            assert actual == expected, hands[Direction.E]
            overcalls.add(expected[0])
    assert len(overcalls) > 5


@pytest.mark.parametrize("system", [two_over_one.SYSTEM, yaml_pilot.SYSTEM])
@pytest.mark.parametrize("hand, call", [
    ("Q4.K73.AQJ85.J92", "2D"),  # The longer; C# passes.
    ("Q4.AQJ85.K732.J9", "2H"),
    ("Q4.KQ73.AQJ85.92", "2D"),
    ("4.KQ732.AQJ85.92", "2H"),
    ("Q4.KQ73.AQJ8.J92", "2D"),
    ("Q4.KQ73.AQJ.J952", "2H"),
])
def test_new_suit_after_an_overcall(system, hand, call):
    hands = {Direction.S: Hand.parse(hand)}
    assert _bid_against(hands, system, "1S 2C")[2][0] == call


@pytest.mark.parametrize("start", [
    "1C 1D 2C",
    "1C 2H 4C",
    "1D 1S 2S",
    "1D 2C 3D",
    "1H 1S 2H",
    "1H 1S 2S",
    "1H 2C 2H 3C",
    "1S 2D 3D",
    "1S 2H 2S Pass 3S",
    "1S 3C 3S",
    "1H 1S 2S 3S",
])
def test_raise_overcalled_like_the_python_rules(start):
    """The whole auction. Only our side: the pilot has no answers to an overcall."""
    for hands in _any_deals(200, start):
        actual = _bid_against(hands, yaml_pilot.SYSTEM, start)
        expected = _bid_against(hands, two_over_one.SYSTEM, start)
        assert [call for call, _, _ in actual] == [call for call, _, _ in expected]
        assert actual[::2] == expected[::2], f"{hands[Direction.N]} {hands[Direction.S]}"


def test_openings_like_the_python_rules():
    covered = {"1C", "1D", "1H", "1S", "1NT"}
    openings = set()
    for hands in _any_deals(2000, "openings"):
        call, notes, shown = _bid(hands, two_over_one.SYSTEM)[0]
        if call in covered:
            assert _bid(hands, yaml_pilot.SYSTEM)[0] == (call, notes, shown), hands[Direction.N]
            openings.add(call)
    assert openings == covered


@pytest.mark.parametrize("text, description", [
    ("hcp 15-17", "15–17 HCP"),
    ("points 8+", "8+ points"),
    ("dummy points 8-9", "8–9 dummy points"),
    ("hearts 4", "4 ♥"),
    ("spades  0-3", "0–3 ♠"),
    ("hearts >= spades", "♥ longer or equal to ♠"),
    ("longest suit clubs", "longest suit is ♣"),
    ("spades > hearts", "♠ longer than ♥"),
    ("pair hearts 8+", "8+ pair ♥"),
    ("not flat", "not flat"),
    ("hearts better than spades", "♥ better than ♠"),
    ("spades better than or equal to hearts", "♠ better or equal to ♥"),
    ("decent spades", "♠ decent+"),
    ("excellent trumps", "♠ excellent+"),
    ("aces 1", "1 Ace"),
    ("pair aces 3-4", "3 or 4 Aces"),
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
    "aces 5", "poor spades",
    # No suit is agreed.
    "trumps 4+", "pair trump points 32+", "key cards 1 or 4", "contract in trumps",
])
def test_bad_condition(text):
    with pytest.raises(ValueError):
        parse_condition(text)


def _record(**fields):
    return {"Id": "1NT", "Parent": None, "Priority": 10, "Condition": None, "Bid": "1NT"} | fields


def _include(table, **fields):
    return {"Parent": None, "Priority": 20, "Include": table} | fields


def _opening_choices(records):
    return bidding_state(Game(), system=RuleBook(records)).choices()


def test_include():
    """The records of the table take the place of the Include."""
    table = [
        _record(Id="t-2C", Parent="t", Bid="2C", Priority=99),
        _record(Id="t-1NT", Parent="t", Bid="1NT", Priority=10, Condition="hearts 5"),
    ]
    choices = _opening_choices([_record(Bid="2D", Id="2D", Priority=30), _include("t"),
                                _record(Condition="flat"), *table])
    assert [str(call) for call in choices] == ["1NT", "2C", "2D"]
    # 1NT can be made for the reasons of both.
    assert choices[Bid(1, Strain.NOTRUMP)].descriptions() == [["flat"], ["5 ♥"]]


def test_include_if_trumps_agreed():
    table = [_record(Id="t-2C", Parent="t", Bid="2C", Condition="trumps 4+")]
    choices = _opening_choices([_record(), _include("t", If="trumps agreed"), *table])
    assert [str(call) for call in choices] == ["1NT"]


def test_general_only_after_a_bid_by_the_opponents():
    records = [_record(), _record(Id="1NT-3C", Parent="1NT", Bid="3C"),
               _record(Id="general-3D", Parent="general", Bid="3D"),
               _record(Id="overcall-2D", Parent="overcall", Bid="2D")]

    def calls(auction):
        game = Game()
        game.auction.parse(auction)
        return [str(call) for call in bidding_state(game, system=RuleBook(records)).choices()]

    assert calls("1NT Pass") == ["3C"]
    assert calls("1NT X") == ["3C"]
    assert calls("1NT 2S") == ["3D"]
    assert calls("1NT") == ["2D"]
    # Nothing of its own follows 3C.
    assert calls("1NT Pass 3C Pass") == ["3D"]


def _overcalled(auction, *records):
    """The choices over an auction that starts with 1C, answered from table t."""
    game = Game()
    game.auction.parse(auction)
    opening = _record(Id="1C", Bid="1C", Overcalled="t")
    records = [_record(Id=f"t-{r['Bid']}", Parent="t", Priority=i) | r
               for i, r in enumerate(records)]
    general = _record(Id="general-7NT", Parent="general", Bid="7NT")
    return bidding_state(game, system=RuleBook([opening, general, *records])).choices()


@pytest.mark.parametrize("auction, expected", [
    # Lower and higher new suit, raise, jump raise, cue bid, jump in their suit.
    ("1C 1H", ["2D", "1S", "2C", "3C", "2H", "3H"]),
    ("1C 2S", ["3D", "3H", "3C", "4C", "3S", "4S"]),
    # Nothing above the 5 level.
    ("1C 4S", ["5D", "5H", "5C", "5S"]),
    ("1C 5D", ["5H", "5S"]),
    # Not overcalled in another suit.
    ("1C Pass", ["7NT"]),
    ("1C 1NT", ["7NT"]),
    ("1C 2C", ["7NT"]),
])
def test_relative_bids(auction, expected):
    words = ["lower new suit", "higher new suit", "raise", "jump raise", "cue bid",
             "jump in their suit"]
    choices = _overcalled(auction, *({"Bid": word} for word in words))
    assert [str(call) for call in choices] == expected


def test_relative_conditions():
    choices = _overcalled("1C 1H", {
        "Bid": "2NT",
        "Condition": "pair partner's suit 8+ & support points 11+ & lower new suit 4"
                     " & higher new suit > lower new suit & level 2-3 & they bid 1D or 1H",
    })
    assert choices[Bid(2, Strain.NOTRUMP)].descriptions() == [
        ["11+ dummy points", "4 ♦", "8+ pair ♣", "♠ longer than ♦"]
    ]


def test_their_suit():
    records = [{"Bid": "2NT", "Condition": "their suit 6+ & they did not bid 1D or 1S"},
               {"Bid": "3NT", "Condition": "they did not bid 1H"}]
    choices = _overcalled("1C 1H", *records)
    assert [str(call) for call in choices] == ["2NT"]
    assert choices[Bid(2, Strain.NOTRUMP)].descriptions() == [["6+ ♥"]]


@pytest.mark.parametrize("auction, forcing", [("1C Pass", True), ("Pass Pass 1C Pass", False)])
def test_forcing_unless_passed_hand(auction, forcing):
    game = Game()
    game.auction.parse(auction)
    book = RuleBook([_record(Id="1C", Bid="1C"), _record(
        Id="1C-1H", Parent="1C", Bid="1H", Forcing="1 round unless passed hand",
        Convention="Mine", Trump="hearts",
    )])
    details = bidding_state(game, system=book).choices()[Bid(1, Strain.HEARTS)]
    assert details.properties.forcing_1_round is forcing
    assert details.properties.trump_suit is Suit.HEARTS
    assert [str(note) for note in details.annotations] == ["Convention: Mine"]


def test_python_uses_a_table_over_an_overcall():
    table = [_record(Id="t-2NT", Parent="t", Bid="2NT", Condition="lower new suit 4")]
    book = RuleBook(table, overcalled={"t": [parse_call("1C")]})

    def choices(auction):
        game = Game()
        game.auction.parse(auction)
        return book.over_overcall("t")(bidding_state(game).next_to_act)

    assert choices("1C 1H")[Bid(2, Strain.NOTRUMP)].descriptions() == [["4 ♦"]]
    assert choices("1C 2C").table is None  # The default of the system.
    with pytest.raises(ValueError, match="The table t is not for 1D"):
        choices("1D 1H")


def test_records_for_some_overcalls():
    """The optional fields also count when their record is left out."""
    records = [
        {"Bid": "X", "Condition": "they bid 1D", "Convention": "Negative Double"},
        {"Bid": "X", "Condition": "they bid 1H & spades 4", "Priority": 5},
        {"Bid": "2NT", "Condition": "partner bid 1D or 1H", "Priority": 6},
    ]
    choices = _overcalled("1C 1H", *records)
    assert [str(call) for call in choices] == ["X"]
    double = choices[parse_call("X")]
    assert [str(note) for note in double.annotations] == ["Convention: Negative Double"]
    assert double.descriptions() == [["4 ♠"]]


def _calls(records, auction, **kwargs):
    game = Game()
    game.auction.parse(auction)
    return [str(call) for call in bidding_state(game, system=RuleBook(records, **kwargs)).choices()]


def test_same_answers_over_a_bid():
    def records(**fields):
        return [_record(), _record(Id="1NT-2C", Parent="1NT", Bid="2C", **fields),
                _record(Id="1NT-2C-3C", Parent="1NT-2C", Bid="3C"),
                _record(Id="general-3D", Parent="general", Bid="3D")]

    assert _calls(records(), "1NT Pass 2C 2S") == ["3D"]
    assert _calls(records(Overcalled="same answers"), "1NT Pass 2C 2S") == ["3C"]


def test_bid_or_double():
    """A double when the opponent has taken the bid, with the same meaning."""
    records = [_record(Overcalled="same answers"),
               _record(Id="1NT-2C", Parent="1NT", Bid="2C or X", Condition="hearts 4"),
               _record(Id="1NT-2C-2H", Parent="1NT-2C", Bid="2H")]
    assert _calls(records, "1NT Pass") == ["2C"]
    assert _calls(records, "1NT 2C") == ["X"]
    assert _calls(records, "1NT 2D") == []
    assert _calls(records, "1NT 2C X Pass") == ["2H"]


def test_python_rules_in_a_table():
    seen = []

    def rules(words):
        seen.append(set(words))
        return [shows(Bid(2, Strain.CLUBS)), shows(Bid(2, Strain.HEARTS))]

    records = [_record(), _record(Id="1NT-2D", Parent="1NT", Bid="2D"),
               _record(Id="1NT-3C", Parent="1NT", Bid="3C", Priority=30),
               {"Parent": "1NT", "Priority": 20, "Include": "python mine"}]
    assert _calls(records, "1NT Pass", python={"mine": rules}) == ["2D", "2C", "2H", "3C"]
    assert seen == [set()]
    with pytest.raises(ValueError, match="no python rules for these: .'mine'"):
        RuleBook(records)
    with pytest.raises(ValueError, match="2D is both before and after"):
        RuleBook([*records, _record(Id="1NT-2D", Parent="1NT", Bid="2D", Priority=40)],
                 python={"mine": rules})


def test_python_answers():
    def choose(words):
        return lambda ps: PositionCalls(ps).add_rules(shows(Bid(3, Strain.HEARTS)))

    records = [_record(Answers="python mine")]
    assert _calls(records, "1NT Pass", python={"mine": choose}) == ["3H"]


def _names(name, **words):
    return {"Names": name, "For": "t", "Words": words}


def test_names():
    """One table for two ranges, also in what follows it."""
    book = RuleBook([
        _names("low", weak="points 0-7"), _names("high", weak="points 0-10 & flat"),
        _record(Id="t-2C", Parent="t", Bid="2C", Condition="weak & hearts 4"),
        _record(Id="t-2C-2D", Parent="t-2C", Bid="2D", Condition="weak"),
    ])
    game = Game()
    game.auction.parse("1NT Pass")
    ps = bidding_state(game).next_to_act
    two_clubs = Bid(2, Strain.CLUBS)

    def shown(names):
        return book.answers("t", names)(ps)[two_clubs].descriptions()

    assert shown("low") == [["0–7 points", "4 ♥"]]
    assert shown("high") == [["0–10 points", "4 ♥", "flat"]]
    assert set(book.words("low")) == {"weak"}
    with pytest.raises(ValueError, match="No names 'middle'"):
        book.answers("t", "middle")


def test_one_bid_with_two_meanings():
    """Different answers are allowed if the auction tells the meanings apart."""
    def records(other):
        return [_record(), _record(Id="1NT-2D", Parent="1NT", Bid="2D", Answers="b",
                                   Condition="partner bid 1NT or 2NT"),
                _include("t", Parent="1NT"),
                _record(Id="t-2D", Parent="t", Bid="2D", Answers="c", Condition=other),
                _record(Id="b-3C", Parent="b", Bid="3C"), _record(Id="c-3D", Parent="c", Bid="3D")]

    game = Game()
    game.auction.parse("1NT Pass 2D Pass")
    system = RuleBook(records("partner did not bid 1NT or 2NT"))
    assert [str(call) for call in bidding_state(game, system=system).choices()] == ["3C"]
    with pytest.raises(ValueError, match="two values for Answers"):
        RuleBook(records("hearts 5"))


def test_include_with_other_answers():
    table = [_record(Id="t-1NT", Parent="t", Answers="t2"),
             _record(Id="t2-2C", Parent="t2", Bid="2C")]
    own = _record(Id="1NT-2D", Parent="1NT", Bid="2D")
    with pytest.raises(ValueError, match="two values for Answers"):
        RuleBook([_record(), own, _include("t"), *table])


@pytest.mark.parametrize("records, message", [
    ([_record(), _record()], "both have priority"),
    ([_record(Id="1N")], "the Id must be 1NT"),
    ([_record(Id="1NT-2C", Parent="1NT", Bid="2C")], "No record has the Id"),
    ([_record(Conditon="flat")], "unknown fields"),
    ([_record(Condition="flet")], "1NT: can not read"),
    ([_record(Announce="a"), _record(Priority=20, Announce="b")], "two values"),
    ([_record(Id="8NT", Bid="8NT")], "is not a call"),
    ([_record(Trump="majors")], "Trump must be one of"),
    ([_record(Forcing="game")], "Forcing can only be"),
    ([_record(Trump="partner's suit")], "needs an overcall"),
    ([_record(Bid="cue bid", Id="cue bid")], "needs an overcall"),
    ([_record(Condition="partner's suit 4")], "can not read"),
    ([_record(Condition="they bid 1H")], "can not read"),
    ([_record(Overcalled="t")], "These tables have no records"),
    ([_names("low", weak="points 0-7")], "These tables have no records"),
    ([_names("low", weak="point 0-7")], "low, weak: can not read"),
    ([_names("low", weak="points 0-7")] * 2, "is there twice"),
    ([_names("low", weak="flat"), _record(Id="t-2C", Parent="t", Bid="2C", Condition="week")],
     "can not read the condition 'week'"),
    ([_record(Id="Pass", Bid="Pass", Overcalled="t"), _record(Id="t-2C", Parent="t", Bid="2C")],
     "Pass can not be overcalled"),
    ([_record(Answers="blackwod")], "These tables have no records: .'blackwod'"),
    ([_record(Answers="t"), _record(Id="t-2C", Parent="t", Bid="2C"),
      _record(Id="1NT-2D", Parent="1NT", Bid="2D")], "both Answers and records of its own"),
    ([_record(Answers="t"), _record(Id="t-5 trumps", Parent="t", Bid="5 trumps")],
     "t-5 trumps: '5 trumps' needs an agreed suit"),
    ([_record(Answers="t"), _record(Id="t-2C", Parent="t", Bid="2C", Condition="trumps 4+")],
     "t-2C: 'trumps 4.' needs an agreed suit"),
    ([_record(), _include("t")], "These tables have no records: .'t'"),
    ([_record(), _include("t") | {"Bid": "2C"}], "needs only a Parent"),
    ([_record(Answers="t"), _record(Id="t-2C", Parent="t", Bid="2C"), _include("t", Priority=10)],
     "1NT and Include: t both have priority 10"),
    ([_record(), _include("t", If="flat")], "If can only be"),
    ([_record(Answers="a"), _include("b", Parent="a"), _include("a", Parent="b")],
     "includes itself"),
])
def test_bad_records(records, message):
    with pytest.raises(ValueError, match=message):
        RuleBook(records)


def test_two_records_run_together(tmp_path):
    path = tmp_path / "rules.yaml"
    path.write_text("- Id: 1NT\n  Bid: 1NT\n\n  Id: 1NT\n  Bid: 1NT\n")
    with pytest.raises(ValueError, match="twice in one record"):
        RuleBook.load(path)
