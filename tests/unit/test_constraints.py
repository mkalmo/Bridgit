import pytest

from bridgit import constraints as c
from bridgit.inference import HandSummary, evaluate
from bridgit.model import PASS, Hand, Suit, parse_call
from fake_position import table

SPADES, HEARTS = Suit.SPADES, Suit.HEARTS
ONE_SPADE = parse_call("1S")


@pytest.fixture
def north():
    return table()[0]


def hand(text):
    return evaluate(Hand.parse(text))


def shown(constraint, call, ps):
    summary = HandSummary()
    constraint.show(call, ps, summary)
    return summary.to_dict()


def test_points(north):
    opening = hand("AKQJ2.K32.432.32")  # 13 HCP, 14 starting points.
    assert c.high_card_points(13, 13).conforms(PASS, north, opening)
    assert c.points((14, 20)).conforms(PASS, north, opening)
    assert not c.points(15, 20).conforms(PASS, north, opening)
    assert shown(c.points(12, 14), PASS, north) == {"points": [12, 14], "starting": [12, 14]}
    assert c.high_card_points(15, 40).describe(PASS, north) == "15+ HCP"


def test_dummy_points_are_for_the_call_or_the_given_suit(north):
    assert shown(c.dummy_points(6, 9), ONE_SPADE, north)["Spades"] == {"dummy": [6, 9]}
    assert shown(c.dummy_points(HEARTS, (6, 9)), ONE_SPADE, north)["Hearts"] == {"dummy": [6, 9]}
    assert c.dummy_points(6, 9).describe(PASS, north) is None


def test_one_text_for_several_point_constraints(north):
    starting, dummy = c.points(6, 9), c.dummy_points(8, 11)
    assert starting.describe_all(ONE_SPADE, north, [starting, dummy]) == "8–11 dummy points"


def test_shape(north):
    five_spades = hand("AKQJ2.K32.432.32")
    assert c.shape(5).conforms(ONE_SPADE, north, five_spades)
    assert not c.shape(HEARTS, 4, 5).conforms(ONE_SPADE, north, five_spades)
    assert c.shape(HEARTS, 3).conforms(ONE_SPADE, north, five_spades)
    assert c.shape(5, 13).describe(ONE_SPADE, north) == "5+ ♠"
    assert c.BALANCED.conforms(ONE_SPADE, north, five_spades)


def test_flat_shows_balanced(north):
    # C# quirk.
    summary = shown(c.FLAT, PASS, north)
    assert summary["balanced"] is True and "flat" not in summary
    assert summary["Clubs"] == {"shape": [3, 4]}


def test_better_suit(north):
    equal_length = hand("KQJ32.65432.A.32")
    # Equal known lengths with the other suit as default fail before quality counts.
    assert not c.better_than(HEARTS).conforms(ONE_SPADE, north, equal_length)
    # With this suit as default, quality breaks the tie.
    assert c.better_or_equal(SPADES, HEARTS).conforms(PASS, north, equal_length)
    assert not c.better_or_equal(HEARTS, SPADES).conforms(PASS, north, equal_length)
    assert not c.longer_than(HEARTS).conforms(ONE_SPADE, north, equal_length)
    assert c.longer_or_equal_to(HEARTS).conforms(ONE_SPADE, north, equal_length)
    assert c.better_than(HEARTS).describe(ONE_SPADE, north) == "♠ better than ♥"


def test_longest_suit_is_lost_on_public_information(north):
    # C# quirk.
    assert c.LONGEST_SUIT.conforms(ONE_SPADE, north, hand("AKQJ2.K32.432.32"))
    assert not c.LONGEST_SUIT.conforms(ONE_SPADE, north, HandSummary())


def test_takeout_suit_skips_the_opponents_suits(north):
    north.opps_pair_state.shown[HEARTS] = north.lho
    summary = hand("KQ32.AKJ32.32.32")
    (takeout, not_cue) = c.takeout_suit(SPADES).constraints
    assert takeout.conforms(PASS, north, summary)
    assert not c.TakeoutSuit().conforms(parse_call("2H"), north, summary)
    assert not_cue.conforms(ONE_SPADE, north)
    assert not not_cue.conforms(parse_call("2H"), north)


def test_opponents_suit_stopped(north):
    north.opps_pair_state.shown[HEARTS] = north.lho
    assert c.OPPS_STOPPED.conforms(PASS, north, hand("AKQJ2.K32.432.32"))
    assert not c.OPPS_STOPPED.conforms(PASS, north, hand("AKQJ2.32.K432.32"))
    assert c.OPPS_STOPPED.conforms(PASS, north, HandSummary())
    assert shown(c.OPPS_STOPPED, PASS, north) == {"Hearts": {"stopped": True}}
    north.partner.public_summary.show_stopped(HEARTS, True)
    assert c.OPPS_STOPPED.conforms(PASS, north, hand("AKQJ2.32.K432.32"))


def test_key_cards(north):
    one_ace_and_king = hand("KQJ32.A32.432.32")
    assert c.key_cards(SPADES, 2, 0).conforms(PASS, north, one_ace_and_king)
    assert not c.key_cards(SPADES, 2, 0, have_queen=False).conforms(PASS, north, one_ace_and_king)
    assert c.key_cards(SPADES, 1, 4).describe(PASS, north) == "1 or 4 key cards"
    assert c.aces(1).describe(PASS, north) == "1 Ace"
    north.partner.public_summary.show_count_aces((2,))
    assert c.pair_aces(3).conforms(PASS, north, one_ace_and_king)
    assert not c.pair_aces(4).conforms(PASS, north, one_ace_and_king)


def test_fit_counts_partners_minimum(north):
    north.partner.public_summary.show_shape(SPADES, 5, 8)
    assert c.fit(SPADES).conforms(PASS, north, hand("432.AKQJ2.432.32"))
    assert not c.fit(9, SPADES).conforms(PASS, north, hand("432.AKQJ2.432.32"))
    assert shown(c.fit(), ONE_SPADE, north) == {"Spades": {"shape": [3, 13]}}


def test_pair_points_use_the_shown_suit(north):
    north.partner.public_summary.show_starting_points(12, 14)
    assert shown(c.pair_points(25, 40), ONE_SPADE, north)["starting"] == [13, 28]
    north.pair_state.shown[SPADES] = north.partner
    north.partner.public_summary.show_long_hand_points(SPADES, 12, 14)
    assert shown(c.pair_points(25, 40), ONE_SPADE, north)["Spades"] == {"dummy": [13, 28]}


def test_auction_facts(north):
    two_spades = parse_call("2S")
    assert not c.IS_REBID.conforms(two_spades, north)
    north.calls.append(ONE_SPADE)
    assert c.IS_REBID.conforms(two_spades, north)
    assert c.is_last_bid(ONE_SPADE).conforms(two_spades, north)
    assert c.is_jump(1).conforms(two_spades, north)
    assert c.not_(c.IS_VUL).describe(PASS, north) == "not vul"
    assert c.partner(c.is_seat(3)).describe(PASS, north) == "partner seat 3"
    assert c.partner(c.has_shown_suit()).describe(ONE_SPADE, north) is None


def test_groups_are_flattened():
    members = list(c.flatten([c.takeout_suit(), None, c.IS_REBID]))
    assert len(members) == 3
    assert not any(isinstance(m, c.ConstraintGroup) for m in members)
