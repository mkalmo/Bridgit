"""Turns a hand of cards into a HandSummary in which everything is known."""

from bridgit.model import SUITS, Card, Rank

from .hand_summary import HandSummary, SuitQuality

_DUMMY_BONUS = (5, 3, 1)  # Void, singleton, doubleton.


def dummy_adjustment(counts, trump):
    """Audrey Grant's points for shortness, with three or more trumps."""
    if counts[trump] < 3:
        return 0
    return sum(_DUMMY_BONUS[count] for count in counts.values() if count < 3)


def _quality(hand, suit, points):
    if points == 10:
        return SuitQuality.SOLID
    if points in (8, 9):
        return SuitQuality.EXCELLENT
    if 3 <= points <= 7:
        return SuitQuality.GOOD if hand.is_good_suit(suit) else SuitQuality.DECENT
    return SuitQuality.POOR


def evaluate(hand):
    summary = HandSummary()
    hcp = hand.high_card_points()
    start = hcp + hand.length_points()
    losers = hand.losers()
    counts = hand.counts_by_suit()
    aces = sum(card.rank == Rank.ACE for card in hand)
    kings = sum(card.rank == Rank.KING for card in hand)

    summary.show_high_card_points(hcp, hcp)
    summary.show_starting_points(start, start)
    summary.show_nt_dummy_points(start, start)
    summary.show_nt_long_hand_points(start, start)
    summary.show_losers(losers, losers)
    summary.show_balanced(hand.is_balanced)
    summary.show_flat(hand.is_4333)
    summary.show_count_aces((aces,))
    summary.show_count_kings((kings,))

    for suit in SUITS:
        count = counts[suit]
        points = hand.high_card_points(suit)
        dummy = hcp + dummy_adjustment(counts, suit)
        quality = _quality(hand, suit, points)
        suit_losers = hand.losers(suit)
        ace = Card(Rank.ACE, suit) in hand
        king = Card(Rank.KING, suit) in hand

        summary.show_shape(suit, count, count)
        summary.show_dummy_points(suit, dummy, dummy)
        summary.show_long_hand_points(suit, start, start)
        summary.show_quality(suit, quality, quality)
        summary.show_suit_losers(suit, suit_losers, suit_losers)
        summary.show_key_cards(suit, (aces + king,))
        summary.show_have_queen(suit, Card(Rank.QUEEN, suit) in hand)
        summary.show_stopped(suit, points + count >= 5)
        # The "rule of 9" count: the length plus the cards from the ten up.
        summary.show_rule_of_9(suit, count + sum(c.rank >= Rank.TEN for c in hand.in_suit(suit)))
        summary.show_first_round_control(suit, count == 0 or ace)
        summary.show_second_round_control(suit, count <= 1 or king)
    return summary
