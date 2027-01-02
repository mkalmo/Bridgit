from bridgit.inference import CombineRule, HandSummary, combine_range, combine_set, combine_value
from bridgit.model import Suit

SHOW, COMMON_ONLY, MERGE = CombineRule


def test_combine_rules():
    assert combine_range((2, 5), (4, 8), SHOW) == (2, 8)
    assert combine_range((2, 5), (4, 8), MERGE) == (4, 5)
    assert combine_range(None, (4, 8), MERGE) == (4, 8)
    assert combine_range((2, 5), None, COMMON_ONLY) is None
    assert combine_set(frozenset({1, 2}), frozenset({2, 3}), MERGE) == {2}
    assert combine_set(frozenset({1}), frozenset({3}), SHOW) == {1, 3}
    assert combine_value(True, False, MERGE) is True
    assert combine_value(None, False, SHOW) is False
    assert combine_value(None, False, COMMON_ONLY) is None


def test_showing_widens_and_merging_narrows():
    first = HandSummary()
    first.show_starting_points(6, 9)
    first.show_starting_points(12, 14)
    assert first.starting_points == first.points == (6, 14)
    second = HandSummary()
    second.show_starting_points(8, 20)
    first.combine(second, MERGE)
    assert first.starting_points == (8, 14)


def test_combine_trims_maximum_lengths():
    shown = HandSummary()
    shown.show_shape(Suit.SPADES, 5, 13)
    known = HandSummary()
    known.combine(shown, MERGE)
    assert known.suits[Suit.SPADES].shape == (5, 13)
    assert known.suits[Suit.HEARTS].shape == (0, 8)


def test_copies_are_independent():
    original = HandSummary()
    original.show_shape(Suit.CLUBS, 3, 3)
    duplicate = original.copy()
    assert duplicate == original
    duplicate.show_shape(Suit.CLUBS, 5, 5)
    assert original.suits[Suit.CLUBS].shape == (3, 3)
    assert duplicate != original
