"""Rannaruutu, as defined in spec/rannaruutu.md."""

import random

import pytest

from bridgit.api import bid_deal, bidding_state, suggest_bid
from bridgit.model import PASS, Bid, Direction, Game, Suit

SYSTEM = "Rannaruutu"


def _bid(hand, auction=""):
    seats = ["-"] * 4
    seats[len(auction.split()) % 4] = hand
    return suggest_bid("N:" + " ".join(seats), "None", auction, system=SYSTEM)


@pytest.mark.parametrize("hand, call", [
    # 1C: 17+, or 18+ if balanced. A five-card major is not balanced.
    ("AKQ2.KQ2.K32.Q32", "1C"),
    ("AK32.KQ32.A5432.", "1D"),
    ("AK32.KQ32.AJ432.", "1C"),
    ("AKJ32.KQ2.K32.Q2", "1C"),
    ("A2.AKJ32.KQ2.432", "1C"),
    ("AKQ2.AKQ.AKQ.432", "1C"),
    # 1NT: 15-17 balanced, also with a five-card minor.
    ("AK32.KQ2.K32.432", "1NT"),
    ("AK32.KQ2.K32.Q32", "1NT"),
    ("A32.K2.KQ2.KJ432", "1NT"),
    # 1H and 1S: five cards, 11-16.
    ("AQ432.K32.Q32.32", "1S"),
    ("K32.AQ432.Q32.32", "1H"),
    ("AK432.KQ2.K32.32", "1S"),
    ("KQ432.AJ432.Q2.2", "1S"),
    ("KQ432.AJ5432.2.2", "2H"),
    ("KQ432.AQ5432.2.2", "1H"),
    ("AQ432.2.2.KQ5432", "1S"),
    # 2C: six clubs, or five and a four-card major.
    ("K32.Q2.32.AQJ432", "2C"),
    ("KQ32.32.K2.AJ432", "2C"),
    ("2.KQ32.K32.AJ432", "2C"),
    ("KQ32.KJ32..A5432", "2C"),
    # 1D: the rest, even with one diamond.
    ("KQ2.32.K32.AJ432", "1D"),
    ("KQ32.KJ32.2.A432", "1D"),
    ("K2.32.AQJ432.K32", "1D"),
    ("K432.Q32.A32.Q32", "1D"),
    # Weak.
    ("KQJ432.32.432.32", "2S"),
    ("32.KQ5432.A2.J32", "2H"),
    ("32.32.AQJ432.Q32", "2D"),
    ("2.32.KQ432.KJ432", "2NT"),
    ("2.KQJ5432.432.32", "3H"),
    ("KQJ5432.2.432.32", "3S"),
    ("32.2.KQJ5432.432", "3D"),
    ("32.2.432.KQJ5432", "3C"),
    ("32.32.432.KQJ432", "3C"),
    ("Q2.J2.K32.J65432", "Pass"),
    # Not enough.
    ("J65432.32.K32.32", "Pass"),
    ("KQJ32.32.Q32.432", "Pass"),
    ("K432.Q32.A32.J32", "Pass"),
])
def test_opening(hand, call):
    assert _bid(hand) == call


@pytest.mark.parametrize("hand, call", [
    ("KQ432.K32.Q32.32", "1S"),
    ("K32.KQ432.Q32.32", "1H"),
    ("K432.Q32.A32.J32", "1D"),
    # No good rebid after 1D.
    ("3.KJ94.K84.QJ974", "Pass"),
    # A normal weak two comes before a light opening.
    ("KQJ432.32.K32.32", "2S"),
    # A five-card weak two needs a good suit and the full six points.
    ("KQJ32.32.Q32.432", "2S"),
    ("32.KQT32.Q32.432", "2H"),
    ("J5432.K2.K32.432", "Pass"),
    ("KQ432.432.432.32", "Pass"),
])
def test_third_seat(hand, call):
    assert _bid(hand, "Pass Pass") == call
    if call != "2S" or "KQJ432" not in hand:
        assert _bid(hand) == "Pass"
        assert _bid(hand, "Pass Pass Pass") == "Pass"


def _random_games(count):
    rng = random.Random(1)
    for board in range(1, count + 1):
        game = Game()
        game.set_standard_board(board)
        game.deal_random_hands(rng)
        game.bid_system_ns = game.bid_system_ew = SYSTEM
        yield game


@pytest.mark.slow
def test_every_hand_with_11_points_opens():
    for game in _random_games(3000):
        state = bidding_state(game)
        for _ in range(4):
            hand = state.next_to_act.direction
            details = state.choices().best_call
            if game.deal[hand].high_card_points() >= 11:
                assert details.call != PASS, game.deal[hand]
            # The rest of the table is made to pass, so that every seat is tried.
            state.make_call(PASS)


def test_what_an_opening_shows_is_true_of_the_hand():
    for game in _random_games(1000):
        state = bidding_state(game)
        while state.opening_bid is None and not state.contract.auction_complete:
            ps = state.next_to_act
            state.make_choice(state.choices().best_call)
            low, high = ps.public_summary.high_card_points
            hand = game.deal[ps.direction]
            assert low <= hand.high_card_points() <= high
            for suit, count in hand.counts_by_suit().items():
                low, high = ps.public_summary.suits[suit].get_shape()
                assert low <= count <= high


def test_one_diamond_does_not_show_diamonds():
    game = Game.from_deal("N:KQ32.KJ32.2.A432 - - -", "None")
    game.bid_system_ns = game.bid_system_ew = SYSTEM
    game.auction.parse("1D")
    pair = bidding_state(game).positions[Direction.N].pair_state
    assert not pair.have_shown_suit(Suit.DIAMONDS)


@pytest.mark.parametrize("auction, hand, call", [
    ("1H", "KQ432.32.A432.32", "1S"),
    # After an overcall by partner, who has 8+ points and five cards.
    ("1D 1H Pass", "432.K32.KJ32.Q32", "2H"),
    ("1D 1H Pass", "A2.K432.KJ32.AQ2", "4H"),
    ("1D 1H Pass", "432.32.KJ32.KQ32", "1NT"),
    # 1C is forcing, but not over an overcall.
    ("1C 1S", "432.5432.432.432", "Pass"),
])
def test_fallback(auction, hand, call):
    assert _bid(hand, auction) == call


def _uncontested(auction):
    return " Pass ".join(auction.split()) + " Pass"


@pytest.mark.parametrize("auction, hand, call", [
    # Responses.
    ("1NT", "432.432.K432.432", "Pass"),
    ("1NT", "K432.432.KQ32.32", "2C"),
    ("1NT", "K432.432.K432.32", "Pass"),
    ("1NT", "432.J5432.432.32", "2D"),
    ("1NT", "J5432.K5432.2.32", "2H"),
    ("1NT", "32.432.32.QJ5432", "2S"),
    ("1NT", "32.432.QJ5432.K2", "2S"),
    ("1NT", "K32.432.KQ32.432", "2NT"),
    ("1NT", "K32.432.KQ32.K32", "3NT"),
    ("1NT", "KQJ.A32.KQ32.K32", "6NT"),
    ("1NT", "K32.A32.KQ32.KJ2", "4NT"),
    ("1NT", "32.432.32.AQ5432", "3C"),
    ("1NT", "KQ5432.32.Q2.432", "3S"),
    # An ace outside is no honour in the suit, and too much besides.
    ("1NT", "32.A32.32.QJ5432", "2S"),
    ("1NT", "A2.32.432.KQ5432", "2S"),
    ("1NT", "KQ5432.32.K2.432", "2H"),
    # Stayman.
    ("1NT 2C", "AK2.KQ2.K432.432", "2D"),
    ("1NT 2C", "AK32.KQ32.K2.432", "2H"),
    ("1NT 2C", "AK32.KQ2.K32.432", "2S"),
    ("1NT 2C", "AK2.KQ2.32.KJ432", "3C"),
    ("1NT 2C", "AK2.KJ2.32.KJ432", "2D"),
    ("1NT 2C 2H", "K2.K432.Q432.432", "3H"),
    ("1NT 2C 2H", "K432.K2.Q432.432", "2NT"),
    ("1NT 2C 2H", "K432.K2.AQ32.432", "3NT"),
    ("1NT 2C 2H 3NT", "AK32.KQ32.K2.432", "4S"),
    ("1NT 2C 2D", "K432.K2.AQ32.432", "3NT"),
    # Transfers.
    ("1NT 2D", "AK32.K2.K432.Q32", "2H"),
    ("1NT 2D 2H", "432.J5432.432.32", "Pass"),
    ("1NT 2D 2H", "432.KQ432.K32.32", "2NT"),
    ("1NT 2D 2H", "432.KQ5432.K2.32", "3H"),
    ("1NT 2D 2H", "432.KQ5432.A2.K2", "4H"),
    ("1NT 2D 2H", "KJ32.KQ432.32.32", "2S"),
    ("1NT 2D 2H 3NT", "AK32.K32.KQ2.432", "4H"),
    ("1NT 2D 2H 3NT", "AK32.K2.KQ32.432", "Pass"),
    ("1NT 2H 2S", "KQ432.K2.AJ32.32", "3D"),
    ("1NT 2H 2S 3D", "A2.AJ32.K432.K32", "3NT"),
    # The minors.
    ("1NT 2S", "AK32.KQ2.K32.432", "2NT"),
    ("1NT 2S", "AK32.KQ2.K32.J32", "3C"),
    ("1NT 2S 3C", "32.432.QJ5432.32", "3D"),
    ("1NT 2S 3C", "32.432.32.QJ5432", "Pass"),
    ("1NT 2S 2NT", "32.432.32.QJ5432", "3C"),
    # The rest.
    ("1NT 2NT", "AK32.KQ2.K32.432", "Pass"),
    ("1NT 2NT", "AK32.KQ2.K32.J32", "3NT"),
    ("1NT 3C", "AK32.KQ2.Q432.K2", "3NT"),
    ("1NT 4NT", "AK32.KQ2.K32.Q32", "6NT"),
])
def test_after_one_notrump(auction, hand, call):
    assert _bid(hand, _uncontested(auction)) == call


@pytest.mark.parametrize("auction, hand, call", [
    # Responses to 1H.
    ("1H", "432.K32.KJ32.Q32", "2H"),
    ("1H", "K32.K32.KJ32.Q32", "2NT"),
    ("1H", "2.K432.KJ32.A432", "2NT"),
    ("1H", "K432.K432.AJ32.2", "2NT"),
    ("1H", "32.K5432.J5432.2", "3H"),
    ("1H", "K432.32.KJ32.432", "1S"),
    ("1H", "432.32.KJ32.K432", "1NT"),
    ("1H", "K32.32.KQ32.K432", "2C"),
    ("1H", "K2.32.AQJ32.K432", "2D"),
    ("1H", "AKQ432.2.A32.K32", "2S"),
    ("1H", "A32.2.AKQ432.K32", "3D"),
    ("1H", "J32.32.J432.Q432", "Pass"),
    # Responses to 1S.
    ("1S", "432.K32.KJ32.Q32", "2S"),
    ("1S", "K432.2.KJ32.A432", "2NT"),
    ("1S", "32.AK432.KJ2.432", "2H"),
    ("1S", "32.KQ432.K32.432", "1NT"),
    ("1S", "2.AKQ432.A32.K32", "3H"),
    # Raises.
    ("1H 2H", "K2.AKJ32.KQ32.32", "3H"),
    ("1H 2H", "K2.AKJ32.Q432.32", "Pass"),
    ("1H 3H", "K2.AKJ32.KQ32.32", "Pass"),
    ("1H 2NT", "K2.AKJ32.Q432.32", "3H"),
    ("1H 2NT", "32.AKJ32.KQJ2.32", "3D"),
    ("1H 2NT", "2.AKJ432.KQ2.Q32", "3D"),
    ("1H 2NT", "K32.AKJ32.KQ.432", "3D"),
    ("1H 2NT", "K32.AKJ32.QJ2.Q2", "3S"),
    ("1H 2NT", "QJ2.AKQ32.J32.Q2", "4H"),
    ("1S 2NT", "AKJ32.KQJ2.32.32", "3H"),
    ("1H 2NT 3H", "K32.K32.KJ32.Q32", "Pass"),
    ("1H 2NT 3H", "K32.K32.KJ32.J32", "Pass"),
    ("1H 2NT 3H", "K32.QJ32.K432.K2", "4H"),
    ("1H 2NT 3H", "K32.K32.KJ32.K32", "4H"),
    ("1H 2NT 4H 6H", "K32.AKJ32.KQ.432", "Pass"),
    # After 1NT.
    ("1H 1NT", "K2.AKJ432.Q32.32", "2H"),
    ("1H 1NT", "K2.AKJ432.K32.32", "3H"),
    ("1H 1NT", "K2.AKJ32.32.Q432", "2C"),
    ("1H 1NT", "AK32.AQJ32.32.32", "2S"),
    ("1H 1NT", "AK2.KQ432.432.32", "Pass"),
    ("1H 1NT 2C", "432.32.KJ32.K432", "Pass"),
    ("1H 1NT 2C", "432.32.KJ432.K32", "2H"),
    # After 1H-1S.
    ("1H 1S", "K432.AKJ32.32.32", "2S"),
    ("1H 1S", "KQ32.AKJ32.Q2.32", "3S"),
    ("1H 1S", "K32.AKJ32.K2.432", "1NT"),
    ("1H 1S", "K2.AKJ32.32.K432", "2C"),
    ("1H 1S 1NT", "KQ432.32.K32.K32", "2C"),
    ("1H 1S 1NT", "KQJ432.32.32.432", "2S"),
    ("1H 1S 1NT 2C", "K2.AKJ32.432.432", "2D"),
    ("1H 1S 1NT 2C", "K32.AKJ32.432.32", "2H"),
    ("1H 1S 1NT 2C", "K32.AKJ32.K32.32", "2S"),
    ("1H 1S 1NT 2C", "K2.AKJ32.K32.432", "2NT"),
    ("1H 1S 1NT 2C 2H", "KQ432.32.K32.K32", "2S"),
    ("1H 1S 1NT 2C 2H", "AQ432.32.K32.K32", "2S"),
    ("1H 1S 1NT 2C 2H", "AQ432.32.K32.KQ2", "4S"),
    ("1H 1S 2C", "KQ432.2.K432.432", "Pass"),
    ("1H 1S 2C", "KQ432.32.A432.32", "2H"),
    # After a new suit at the two level.
    ("1H 2C", "K2.AKJ432.432.32", "2H"),
    ("1H 2C", "K2.AKJ432.K32.32", "3H"),
    ("1H 2C", "AK32.AQJ32.32.32", "2S"),
    ("1H 2C", "A432.AQJ32.32.32", "2H"),
    ("1H 2C", "K32.AKJ32.432.32", "2NT"),
    ("1S 2H", "AKJ32.K32.432.32", "3H"),
    ("1S 2H", "AKJ32.K32.KQ2.32", "4H"),
    ("1S 2D 2H", "32.K432.AQJ2.K32", "4H"),
    ("1H 2C 2H", "K32.2.AQ32.KJ432", "3NT"),
    ("1S 2D 2H 3D", "AKJ32.KQ32.32.Q2", "3NT"),
    ("1S 2D 2H 3D", "AKJ32.Q432.32.Q2", "Pass"),
    # After a strong jump.
    ("1H 2S", "32.AKJ32.K32.432", "4S"),
    ("1H 3D", "K2.AKJ432.32.432", "3H"),
])
def test_after_one_of_a_major(auction, hand, call):
    assert _bid(hand, _uncontested(auction)) == call


@pytest.mark.parametrize("auction, hand, call", [
    # Responses.
    ("1C", "432.432.432.5432", "1D"),
    ("1C", "KQ432.Q2.432.432", "1D"),
    ("1C", "KQ432.K2.432.432", "1S"),
    ("1C", "KQ432.KQ432.2.32", "1S"),
    ("1C", "K2.AQ432.432.432", "1H"),
    ("1C", "K2.2.432.AQ65432", "2C"),
    ("1C", "K2.32.AQ432.5432", "2D"),
    ("1C", "K32.32.AQ432.432", "1NT"),
    ("1C", "K432.K32.A32.432", "1NT"),
    ("1C", "K432.K32.A32.Q32", "2NT"),
    ("1C", "K432.K32.A32.A32", "1NT"),
    ("1C", "KQ5432.32.432.32", "2S"),
    ("1C", "QJ5432.32.432.32", "1D"),
    ("1C", "32.KQ5432.Q32.32", "2H"),
    ("1C", "K432.Q432.A432.2", "1NT"),
    ("1C", "2.Q432.A432.K432", "1NT"),
    # Rebids after 1D.
    ("1C 1D", "AK32.KQ2.K32.A32", "1NT"),
    ("1C 1D", "AK32.AQ2.K32.A32", "2NT"),
    ("1C 1D", "AK32.AQ2.AK2.AJ2", "3NT"),
    ("1C 1D", "AK32.K2.KQ432.A2", "1NT"),
    ("1C 1D", "AQ432.KQ2.K32.A2", "1S"),
    ("1C 1D", "AKQ32.AK2.AQ2.32", "2S"),
    ("1C 1D", "A2.32.AQ2.AKQ432", "2C"),
    ("1C 1D", "2.AK2.AQ2.AKQ432", "3C"),
    ("1C 1D", "2.AK32.AQ32.KJ32", "2C"),
    ("1C 1D", "AK32.KQ32.AQ32.2", "2D"),
    # Stayman, and the rest over no-trump.
    ("1C 1D 1NT", "K432.K32.432.432", "2C"),
    ("1C 1D 1NT", "K432.Q32.432.432", "Pass"),
    ("1C 1D 1NT", "KJ432.K2.432.432", "3S"),
    ("1C 1D 1NT", "Q5432.432.432.32", "2S"),
    ("1C 1D 1NT", "K32.K32.5432.432", "2NT"),
    ("1C 1D 1NT 2C", "AK32.KQ2.K32.A32", "2S"),
    ("1C 1D 1NT 2C 2S", "K432.K32.432.432", "3S"),
    ("1C 1D 1NT 2C 2S", "K432.K32.J32.432", "4S"),
    ("1C 1D 1NT 2C 2H", "K432.K32.J32.432", "3NT"),
    ("1C 1D 1NT 2C 2H 3NT", "AK32.KQ32.K2.A32", "4S"),
    ("1C 1D 1NT 2NT", "AK32.KQ2.K32.A32", "3NT"),
    ("1C 1D 2NT", "K432.J32.432.432", "3C"),
    ("1C 1D 2NT", "Q432.J32.432.432", "Pass"),
    ("1C 1D 2NT", "J65432.432.32.32", "4S"),
    ("1C 1D 2NT 3C", "AK2.AQ2.K432.A32", "3D"),
    ("1C 1D 2NT 3C 3D", "K432.J32.432.432", "3NT"),
    # Limited hands after 1D.
    ("1C 1D 1S", "32.5432.5432.432", "Pass"),
    ("1C 1D 1S", "K32.5432.5432.32", "2S"),
    ("1C 1D 1S", "K32.K432.5432.32", "3S"),
    ("1C 1D 1S", "32.KQ432.432.432", "2H"),
    ("1C 1D 1S", "32.K432.Q432.432", "1NT"),
    ("1C 1D 1S 1NT", "AKQ32.AQ2.A32.32", "2NT"),
    ("1C 1D 1S 1NT", "AKQ32.AK2.A32.32", "2NT"),
    ("1C 1D 1S 1NT", "AKQ32.AK2.AJ2.32", "3NT"),
    ("1C 1D 1S 1NT", "AKQ32.AQ32.K2.32", "2H"),
    ("1C 1D 1S 2S", "AKQ32.AK2.A32.32", "3S"),
    ("1C 1D 1H 1S", "AK32.AKQ32.A2.32", "4S"),
    ("1C 1D 2C 2S", "7.4.AKJ72.AKQT85", "3D"),
    # A jump is forcing to game.
    ("1C 1D 2S", "2.5432.5432.5432", "2NT"),
    ("1C 1D 2S", "432.432.5432.432", "3S"),
    # Weak twos.
    ("1C 2H", "AK32.32.AK32.Q32", "Pass"),
    ("1C 2H", "AK32.K2.AK32.Q32", "3H"),
    ("1C 2H", "AK32.A2.AK32.Q32", "4H"),
    ("1C 2H 3H", "32.KQ5432.J32.32", "4H"),
    ("1C 2H 3H", "32.KQ5432.432.32", "Pass"),
    # Game-forcing auctions.
    ("1C 1S", "K32.AKJ2.KQ32.J2", "4S"),
    ("1C 1S", "K32.AKJ2.AKQ2.J2", "2S"),
    ("1C 1S 2S", "AQJ32.K32.K32.32", "3D"),
    ("1C 1S 2S", "KQ432.K2.432.432", "4S"),
    ("1C 1S", "K2.AKJ2.KQ2.QJ32", "2H"),
    ("1C 1S", "K2.AK2.KQ32.K432", "1NT"),
    ("1C 1S 1NT", "KQJ432.K2.432.32", "2S"),
    ("1C 1NT", "AK32.KQ2.K32.A32", "2C"),
    ("1C 1NT", "AK432.KQ2.K32.A2", "2S"),
    ("1C 1NT 2C", "K432.K32.A32.432", "2S"),
    ("1C 1NT 2C 2S", "AK32.KQ2.K32.A32", "4S"),
    ("1C 1NT 2C 2S 4S", "QJ32.A32.AQ4.KJ2", "4NT"),
    ("1C 1NT 2C 2D", "AK32.KQ2.K32.A32", "3NT"),
    ("1C 2NT", "AK2.KQ2.K432.AK2", "6NT"),
    ("1C 2NT", "AK2.KQ2.K432.A32", "3NT"),
    ("1C 2NT", "AK2.KQ2.K432.AJ2", "4NT"),
    ("1C 2NT", "AK2.KQ2.KQ32.A32", "6NT"),
])
def test_after_one_club(auction, hand, call):
    assert _bid(hand, _uncontested(auction)) == call


def test_after_one_club_doubled():
    assert _bid("KQ432.K2.432.432", "1C X") == "1S"
    assert _bid("432.432.432.5432", "1C X") == "Pass"


@pytest.mark.parametrize("auction, hand, call", [
    # Responses.
    ("1D", "J32.J32.J432.Q32", "Pass"),
    ("1D", "K432.K432.432.32", "1H"),
    ("1D", "KQ432.K432.32.32", "1S"),
    ("1D", "K432.32.2.AQ5432", "1S"),
    ("1D", "K432.A32.KQ2.A32", "1S"),
    # The strong jumps need 17 points.
    ("1D", "KQ432.A2.K32.K32", "1S"),
    ("1D", "AKQ32.A2.K32.J32", "2S"),
    ("1D", "K2.32.K32.AQJ432", "2C"),
    ("1D", "K2.A2.K32.AQJ432", "3C"),
    ("1D", "432.32.32.AKJ432", "1NT"),
    ("1D", "K32.32.32.AKJ432", "2C"),
    ("1D", "K32.A32.Q32.Q432", "2NT"),
    ("1D", "K32.A32.K32.K432", "3NT"),
    ("1D", "AK2.A32.K32.K432", "2C"),
    # After 1D-1H and 1D-1S.
    ("1D 1H", "K32.KQ32.A432.32", "2H"),
    ("1D 1H", "K2.KQ32.AK432.32", "3H"),
    ("1D 1H", "KQ32.32.A432.K32", "1S"),
    ("1D 1H", "KQ2.32.A432.K432", "1NT"),
    ("1D 1H", "K2.32.AK32.Q5432", "2C"),
    ("1D 1H", "K2.32.AKJ432.K32", "3D"),
    ("1D 1S", "2.KQ32.AK432.K32", "2H"),
    ("1D 1S", "32.KQ32.A5432.K2", "2D"),
    ("1D 1H 1S", "KQ32.A432.K32.32", "3S"),
    ("1D 1H 1S", "32.K432.Q432.K32", "1NT"),
    ("1D 1H 1S 1NT", "KQ32.2.AK432.432", "2D"),
    ("1D 1H 1NT", "K2.KQ432.432.K32", "2C"),
    ("1D 1H 1NT", "32.KQJ432.432.32", "2H"),
    ("1D 1H 2C", "KQ2.KJ432.432.Q2", "2NT"),
    ("1D 1H 2C", "432.K5432.K432.2", "2D"),
    ("1D 1H 3H", "432.KQ32.K432.32", "Pass"),
    ("1D 1H 3H", "432.KQ32.A432.32", "4H"),
    # Checkback. The same major is a minimum, and the other a maximum.
    ("1D 1H 1NT 2C", "KQ2.32.A432.K432", "2D"),
    ("1D 1H 1NT 2C", "KQ2.432.A432.K32", "2H"),
    ("1D 1H 1NT 2C", "KQ2.K32.A432.Q32", "2S"),
    ("1D 1H 1NT 2C", "KQ2.K2.A432.Q432", "2NT"),
    ("1D 1S 1NT 2C", "432.KQ2.A432.K32", "2S"),
    ("1D 1S 1NT 2C", "K32.KQ2.A432.Q32", "2H"),
    ("1D 1H 1S 2C", "KQ32.Q32.A5432.2", "2H"),
    ("1D 1H 1NT 2C 2S", "K2.KQ432.432.K32", "4H"),
    ("1D 1H 1NT 2C 2D", "K2.KQ432.432.K32", "2NT"),
    ("1D 1H 1NT 2C 2D", "K2.KQ432.432.AK2", "3NT"),
    ("1D 1H 1NT 2C 2H", "K2.KQ432.432.K32", "Pass"),
    ("1D 1H 1NT 2C 2H", "K2.KQ432.432.AK2", "4H"),
    ("1D 1H 1NT", "K2.KQJ432.432.A2", "4H"),
    ("1D 1H 2C", "A2.KQ432.432.A32", "3NT"),
    # The other major is not artificial after 2C, and there is no fourth suit forcing.
    ("1H 1S 2C", "KQ432.32.AQ32.K2", "3NT"),
    # The rest.
    ("1D 1NT", "K2.32.AK32.Q5432", "2C"),
    ("1D 1NT", "KQ2.432.A432.K32", "Pass"),
    ("1D 2NT", "KQ2.432.A432.K32", "Pass"),
    ("1D 2NT", "KQ2.432.A432.KJ2", "3NT"),
    ("1D 2S", "K32.K2.AJ432.Q32", "4S"),
    ("1D 2C", "K2.32.AK432.5432", "3C"),
    ("1D 2C 3NT", "AK2.AJ2.K32.K432", "4NT"),
])
def test_after_one_diamond(auction, hand, call):
    assert _bid(hand, _uncontested(auction)) == call


@pytest.mark.parametrize("auction, hand, call", [
    ("2C", "KQ432.32.Q432.32", "2S"),
    ("2C", "K32.A32.Q5432.K2", "2NT"),
    ("2C", "K432.A32.Q432.K2", "2D"),
    ("2C", "K32.A32.KQ432.K2", "2D"),
    ("2C", "KQ432.A32.K32.K2", "3S"),
    ("2C", "K32.32.K432.Q432", "3C"),
    ("2C", "K32.32.K5432.432", "Pass"),
    ("2C 2D", "K432.K2.32.AQ432", "2S"),
    ("2C 2D", "K432.KQ32..AQ432", "2H"),
    ("2C 2D", "K2.K32.32.AQ5432", "3C"),
    ("2C 2D", "K2.KQ2.32.AQ5432", "2NT"),
    ("2C 2D", "2.KQ32.K2.AQ5432", "3H"),
    ("2C 2D", "2.32.KQ32.AK5432", "3C"),
    ("2C 2D", "2.K2.KQ32.AK5432", "3D"),
    ("2C 2D 2S", "K432.A32.Q432.K2", "3S"),
    ("2C 2D 2S", "K432.A32.KQ32.K2", "4S"),
    ("2C 2D 2S", "K32.A432.KQ32.K2", "3NT"),
    ("2C 2D 3C", "K432.A32.Q432.K2", "Pass"),
    ("2C 2D 3H", "K32.A432.Q432.K2", "4H"),
    ("2C 2S", "K32.K2.K2.AQ5432", "3S"),
    ("2C 2S", "2.K32.K32.AQ5432", "3C"),
    ("2C 3S", "2.K32.K32.AQ5432", "3NT"),
])
def test_after_two_clubs(auction, hand, call):
    assert _bid(hand, _uncontested(auction)) == call


@pytest.mark.parametrize("auction, hand, call", [
    # Weak twos.
    ("2H", "AK32.K32.AQ32.32", "2NT"),
    ("2H", "AQJ32.2.K432.Q32", "2S"),
    ("2H", "AQJ32.2.AK32.Q32", "3S"),
    ("2H", "K32.K32.KJ32.432", "3H"),
    ("2H", "2.K432.KJ432.432", "4H"),
    ("2H", "AQ32.2.KJ32.K432", "Pass"),
    ("2H 2NT", "K2.KJ5432.432.32", "3C"),
    ("2H 2NT", "32.KQ5432.432.Q2", "3D"),
    ("2H 2NT", "K2.KJ5432.432.Q2", "3H"),
    ("2H 2NT", "K2.KQ5432.432.J2", "3S"),
    ("2H 2NT 3C", "AK32.K32.AQ32.32", "3H"),
    ("2H 2NT 3C", "AK32.K32.AKJ2.32", "4H"),
    ("2H 2NT 3H", "AK32.K32.AQ32.32", "4H"),
    ("2H 2NT 3H", "AKQ2.2.AQ32.K432", "3NT"),
    ("2D 2NT 3D", "AK32.K32.K32.A32", "3NT"),
    ("2D 2NT 3D", "AK32.K32.Q32.A32", "3NT"),
    ("2D 2NT 3D", "AK32.K32.J32.A32", "Pass"),
    ("2H 2S", "K32.KJ5432.K2.32", "3S"),
    ("2H 3C", "K2.KJ5432.432.32", "3H"),
    ("2H 3C", "K2.KJ5432.Q32.32", "3NT"),
    ("2S 3H", "KJ5432.Q32.32.32", "4H"),
    # Both minors.
    ("2NT", "K432.K432.432.32", "3D"),
    ("2NT", "K432.K432.32.432", "3C"),
    ("2NT", "KQ32.KQ32.32.432", "3C"),
    ("2NT", "A432.A32.2.KQ432", "5C"),
    ("2NT", "AKQ2.AKJ2.K32.32", "3NT"),
    ("2NT", "AKQ432.AK2.32.32", "3S"),
    ("2NT 3S", "2.2.KJ5432.QJ432", "4S"),
    # Preempts.
    ("3H", "AQJ432.2.AK2.432", "3S"),
    ("3H", "A32.K32.AJ32.432", "4H"),
    ("3H", "AQ32.2.K5432.432", "Pass"),
    ("3H 3S", "32.KQJ5432.432.2", "4S"),
    ("3H 3S", "2.KQJ5432.432.32", "Pass"),
    ("3H 3S", "2.KQJ5432.K32.32", "3NT"),
    ("3C", "AK32.AK32.432.Q2", "3NT"),
    ("3D", "KQ2.KJ2.432.KJ32", "Pass"),
])
def test_after_a_weak_opening(auction, hand, call):
    assert _bid(hand, _uncontested(auction)) == call


def _is_game(bid):
    if bid.suit is None:
        return bid.level >= 3
    return bid.level >= (4 if bid.suit.is_major else 5)


@pytest.mark.slow
def test_forcing_bids_are_not_passed():
    """After every opening, with silent opponents."""
    count = 0
    for game in _random_games(6000):
        state = bidding_state(game)
        opener = None
        ours = []
        while not state.contract.auction_complete:
            ps = state.next_to_act
            choices = state.choices()
            details = choices.best_call or choices.pass_call()
            if opener is None:
                if details.call != PASS:
                    opener = ps
            elif ps not in (opener, opener.partner):
                state.make_call(PASS)
                continue
            if ps.forced_to_bid:
                count += 1
                assert details.call != PASS, (game.deal.to_pbn(game.dealer), ours)
            ours.append(str(details.call))
            state.make_choice(details)
            for suit, cards in game.deal[ps.direction].counts_by_suit().items():
                low, high = ps.public_summary.suits[suit].get_shape()
                assert low <= cards <= high, (game.deal.to_pbn(game.dealer), ours)
            low, high = ps.public_summary.high_card_points or (0, 40)
            points = game.deal[ps.direction].high_card_points()
            assert low <= points <= high, (game.deal.to_pbn(game.dealer), ours)
        else:
            if opener is not None:
                bid = state.contract.bid
                if opener.pair_state.forced_to_game:
                    assert _is_game(bid), (game.deal.to_pbn(game.dealer), ours)
    assert count > 500


@pytest.mark.slow
def test_whole_auctions():
    strong = 0
    for game in _random_games(1500):
        calls = [details.call for details in bid_deal(game)]
        opening = next((i for i, call in enumerate(calls) if call != PASS), None)
        if opening is not None and calls[opening] == Bid(1, Suit.CLUBS):
            strong += 1
            assert calls[opening + 1] != PASS or calls[opening + 2] != PASS
    assert strong > 50


@pytest.mark.parametrize("auction, hand, call", [
    # Overcalls and jumps.
    ("1H", "KQJ32.32.K32.432", "1S"),
    ("1H", "KQJ432.32.K32.32", "2S"),
    ("1H", "KQJ432.32.AK2.32", "1S"),
    ("1S", "32.K2.KQJ32.A432", "2D"),
    ("1S", "432.2.J8743.AKQ2", "Pass"),
    ("1S", "32.2.432.KQJ5432", "3C"),
    ("1H", "K2.AQ2.KQ32.K432", "1NT"),
    ("1H Pass Pass", "K2.AQ2.K432.J432", "1NT"),
    ("1H", "32.2.KQ432.KJ432", "2NT"),
    ("2H", "2.2.AQ5432.KQJ32", "4NT"),
    # Over a weak two 2NT is natural.
    ("2H", "K2.AQ2.KQ32.K432", "2NT"),
    # Takeout doubles.
    ("1H", "KQ32.2.A432.K432", "X"),
    ("1H", "K432.2.A432.Q432", "Pass"),
    ("1H", "KQ32.2.A432.J432", "X"),
    ("1H", "AKQ32.32.AK2.432", "X"),
    ("1H", "K32.K432.A432.K2", "Pass"),
    ("1H Pass 1NT", "AQ32.K86.AQ53.QJ", "X"),
    ("1H Pass 1S", "32.2.AQ432.KQJ32", "X"),
    # Two suits: the higher one is overcalled.
    ("1H", "KQ432.2.32.AJ432", "1S"),
    ("1S", "2.KQ432.AQ432.32", "2H"),
    # The artificial 1C and 1D.
    ("1C", "32.32.Q32.AKJ432", "X"),
    ("1C", "KQ432.KJ32.32.32", "2C"),
    ("1C", "KQ432.K32.432.32", "1S"),
    ("1D", "KQ32.2.AJ32.K432", "X"),
    ("1D", "32.K32.AQJ32.K32", "2D"),
    # 1NT.
    ("1NT", "AK32.KQ2.K32.Q32", "X"),
    ("1NT", "KQ432.KJ32.32.32", "2C"),
    ("1NT", "KQJ32.K2.K32.432", "2S"),
    # Preempts.
    ("3H", "KQ32.2.A432.KQ32", "X"),
    ("3H", "KQJ432.2.A32.K32", "3S"),
    ("3H", "K32.AQ2.AK32.Q32", "3NT"),
])
def test_defence(auction, hand, call):
    assert _bid(hand, auction) == call


@pytest.mark.parametrize("auction, hand, call", [
    # After an overcall.
    ("1H 1S Pass", "K32.432.KQ32.432", "2S"),
    ("1H 1S Pass", "K432.2.Q5432.432", "Pass"),
    ("1H 1S Pass", "K32.432.AK32.Q32", "3S"),
    ("2C 2H Pass", "32.K32.AK32.K432", "4H"),
    # A jump overcall is answered like a weak two.
    ("1D 2H Pass", "AK32.K2.AQ32.432", "2NT"),
    ("1D 2H Pass 2NT Pass", "K2.KJ5432.432.32", "3C"),
    ("1H 1S Pass", "K32.432.AK32.AQ2", "4S"),
    ("1H 1S Pass", "32.432.A32.AQ432", "2C"),
    ("1C 1S Pass", "K32.432.AK32.Q32", "3S"),
    ("1H 1S Pass 3S Pass", "KQ432.32.K32.432", "Pass"),
    ("1H 1S Pass 3S Pass", "AQ432.32.KQ32.Q2", "4S"),
    # After a takeout double.
    ("1H X Pass", "Q432.432.J32.432", "1S"),
    ("1H X Pass", "KQ32.432.K32.432", "1S"),
    ("1H X Pass", "KQ32.432.K32.J32", "2S"),
    ("1H X Pass", "K32.KQ2.J432.J32", "1NT"),
    ("1H X Pass", "K32.AQ2.K432.J32", "3NT"),
    ("1H X Pass", "AQ432.432.K32.K2", "4S"),
    ("1H X Pass", "AQ32.432.K32.K32", "2H"),
    ("1H X Pass 1S Pass", "KJ32.2.A432.KQ32", "Pass"),
    ("1H X Pass 1S Pass", "KQJ2.2.AK32.K432", "2S"),
    ("1H X Pass 2S Pass", "KQ32.2.AK32.J432", "Pass"),
    ("1H X Pass 2S Pass", "KQ32.2.AK32.Q432", "4S"),
    ("3H X Pass", "KQ32.432.K32.Q32", "4S"),
    # Both minors.
    ("1H 2NT Pass", "K432.K432.432.32", "3D"),
    # Against 1C and 1NT.
    ("1NT 2C Pass", "K32.432.Q432.432", "2H"),
    ("1NT 2C Pass", "K432.32.Q432.432", "2S"),
    ("1NT X Pass", "32.J65432.432.32", "2H"),
    ("1C X Pass", "432.32.Q432.K432", "2C"),
])
def test_advances(auction, hand, call):
    assert _bid(hand, auction) == call


@pytest.mark.parametrize("auction, hand, call", [
    # Over a weak two that partner doubled.
    ("2H X Pass", "Q432.432.J32.432", "2S"),
    ("2H X Pass", "32.432.J5432.432", "3D"),
    ("2H X Pass", "32.432.KQ432.Q32", "3D"),
    ("2H X Pass", "32.432.KQ432.K32", "3D"),
    ("2H X Pass", "32.432.KQ432.KJ2", "3D"),
    ("2H X Pass", "KQ32.432.K32.J32", "3S"),
    ("2H X Pass", "KQ432.432.K32.J2", "3S"),
    ("2H X Pass", "KQ32.432.K32.AQ2", "3H"),
    ("2H X Pass", "K32.432.KQ32.AQ2", "3H"),
    ("2H X Pass", "K32.AQ2.KQ32.432", "3NT"),
    # Over an overcall of partner's 1NT.
    ("1NT 2H", "Q5432.32.432.432", "2S"),
    ("1NT 2H", "KQ432.32.K32.432", "2S"),
    ("1NT 2H", "KQ432.32.K32.K32", "3S"),
    ("1NT 2H", "32.432.KJ5432.32", "3D"),
    ("1NT 2H", "K32.KJ32.K32.432", "X"),
    ("1NT 2H", "K32.K32.KQ32.432", "3NT"),
    ("1NT 2H", "K432.32.K32.5432", "Pass"),
    ("1NT 2H", "K32.K32.K432.432", "2NT"),
    ("1NT 2H 2NT Pass", "AK32.A32.KQ2.432", "3NT"),
    ("1NT 2H", "K432.32.AQ32.K32", "3H"),
    ("1NT 2C", "K32.K32.KQ32.432", "3NT"),
])
def test_over_two_of_a_suit(auction, hand, call):
    assert _bid(hand, auction) == call


@pytest.mark.parametrize("auction, hand, call", [
    # 1C.
    ("1C 1S", "32.KQ432.K32.432", "2H"),
    ("1C 1S", "KQ2.432.K432.432", "1NT"),
    ("1C 1S", "432.K32.Q432.J32", "X"),
    ("1C 1S", "432.5432.432.432", "Pass"),
    ("1C 1S", "432.KQ2.Q432.432", "X"),
    ("1C 1S", "432.KQ2.K432.432", "2S"),
    ("1C 1S", "KQ432.KQ2.32.432", "1NT"),
    # Their suit asked for a stopper.
    ("1C 1S 2S Pass", "KJ2.A2.AK432.K32", "3NT"),
    ("1C 1S 2S Pass", "K2.AKQJ32.A32.32", "3H"),
    ("1C 1S 2S Pass", "32.A2.AKQ32.KQ32", "3D"),
    # Over a double a redouble is 5-7 points.
    ("1C X", "432.K32.Q432.J32", "XX"),
    ("1C X", "432.KQ2.Q432.432", "XX"),
    ("1C X", "432.Q32.Q432.432", "Pass"),
    ("1C X", "Q65432.32.K32.32", "2S"),
    ("1C X Pass Pass", "AKQ32.AK2.K32.32", "1S"),
    # Opener bids a good suit when partner passes, with a jump from 21 points and six cards.
    ("Pass Pass 1C 1S Pass Pass", "QT.AK9653.AKJ4.A", "3H"),
    ("1C 1S Pass Pass", "2.AKQ432.AKQ2.A2", "3H"),
    ("1C 1S Pass Pass", "32.AK9653.AKJ4.A", "2H"),
    ("1C 1S Pass Pass 3H Pass", "98542.JT42..Q872", "4H"),
    ("1C 1S Pass Pass 3H Pass", "98542.J2.K72.872", "4H"),
    ("1C 1S Pass Pass 3H Pass", "98542.J2.972.872", "Pass"),
    ("1C 1S Pass Pass 3H Pass", "KJ542.2.972.8732", "3NT"),
    ("1C 1S Pass Pass", "32.AKQ32.AK2.K32", "2H"),
    ("1C 1S Pass Pass", "2.AK2.AKQ432.K32", "2D"),
    ("1C 1S Pass 2S", "32.AKQ432.AK2.K2", "3H"),
    ("1C 1S Pass Pass", "2.AKJ2.AQ32.KQ32", "X"),
    ("1C 1S Pass Pass", "2.AKQ32.AKQ2.AK2", "X"),
    ("1C X Pass Pass", "AKQ2.AK2.K32.432", "1NT"),
    ("1C X Pass Pass", "AK2.AK32.2.KJ432", "Pass"),
    ("1C X Pass Pass", "AKQ32.AK2.AK2.32", "2S"),
    ("1C X", "K32.KQ2.5432.432", "1NT"),
    ("1C X", "432.KQ432.K32.32", "1H"),
    ("1C X XX Pass", "AKQ32.AK2.K32.32", "1S"),
    ("1C X XX Pass", "AK2.KQ2.K32.AJ32", "3NT"),
    ("1C 3S", "432.KQ2.K432.432", "3NT"),
    ("1C 1S 2H Pass", "A2.KJ2.AK432.K32", "4H"),
    ("1C 1S X Pass", "32.AKQ32.AK2.K32", "2H"),
    ("1C 1S X Pass", "32.AKQ32.AK2.KJ2", "3H"),
    # Opener's suit is five cards, and forcing at the one level.
    ("1C 1H X Pass", "AKJ95.63.AQ64.A7", "1S"),
    ("1C 1H X Pass", "AKQ2.32.AK32.Q32", "1NT"),
    ("1C 1H X Pass 1S Pass", "Q76.T2.KJ32.J643", "4S"),
    ("1C 1H X Pass 1S Pass", "Q76.T2.KJ32.6543", "3S"),
    ("1C 1H X Pass 1S Pass", "76.T2.KJ432.J643", "2D"),
    ("1C 1H X Pass 1S Pass", "76.T32.KJ32.J643", "1NT"),
    ("1C 1H X Pass 1S Pass 3S Pass", "AKJ95.63.AQ64.K7", "Pass"),
    ("1C 1H X Pass 1S Pass 3S Pass", "AKJ95.63.AQ64.A7", "Pass"),
    ("1C 1H X Pass 1S Pass 3S Pass", "AKJ95.63.AQ64.AJ", "4S"),
    ("1C X XX Pass 1D Pass", "K32.K32.5432.432", "2D"),
    # Also when they overcall 1D.
    ("1C Pass 1D 1H", "AKQ32.32.AK2.Q32", "1S"),
    ("1C Pass 1D 1H", "AKQ2.32.AK32.Q32", "X"),
    ("1C Pass 1D 1H", "AKQ2.432.AK2.Q32", "X"),
    ("1C Pass 1D 1H", "AKQ.432.AK32.Q32", "Pass"),
    ("1C Pass 1D 1S", "2.AKQ2.AK32.Q432", "X"),
    ("1C Pass 1D 2C", "AQ2.AKQ2.K32.432", "X"),
    ("1C Pass 1D 1H X Pass", "5432.432.432.432", "1S"),
    ("1C Pass 1D 1H X Pass", "K432.432.K32.432", "2S"),
    ("1C Pass 1D 1H", "AK32.KQ2.AQ32.32", "1NT"),
    ("1C Pass 1D 2H", "AKQ2.32.AK32.Q32", "X"),
    # Raises and their suit.
    ("1H 1S", "432.K32.KQ32.432", "2H"),
    ("1H 1S", "432.K32.AQ32.K32", "2S"),
    ("1H 1S", "2.K5432.Q5432.32", "3H"),
    ("1H 1S 2S Pass", "K2.AQ432.K432.32", "3H"),
    ("1H 1S 2S Pass", "K2.AQ432.AQ32.32", "4H"),
    # New suits and doubles.
    ("1D 1H", "K432.432.K432.32", "X"),
    ("1D 1H", "KQ432.432.K32.32", "1S"),
    ("1S 2C", "32.KQ32.K432.432", "X"),
    ("1S 2C", "32.KQ432.A432.K2", "2H"),
    ("1S 2C X Pass", "AQ432.K432.K32.2", "2H"),
    ("1S 2C X Pass", "AQ432.32.Q2.AQ32", "Pass"),
    ("1D 1S", "KQ2.432.K432.432", "1NT"),
    ("1D 1S", "KQ2.432.AK32.K32", "3NT"),
    ("1H 1NT", "KQ2.32.AQ32.5432", "X"),
    ("2C 2H", "K32.432.K432.K32", "3C"),
    # A raise and a natural 2C after a third-seat opening.
    ("Pass Pass 1S Pass", "K32.432.AQ32.432", "2S"),
    ("Pass Pass 1S Pass", "K32.432.KQ32.432", "2S"),
])
def test_opponents_come_in(auction, hand, call):
    assert _bid(hand, auction) == call


@pytest.mark.parametrize("auction, hand, call", [
    # Partner doubled and the next opponent bid. A weak hand passes.
    ("2D X 3D", "QJ875.AT976.2.82", "3S"),
    ("2D X 3D", "J8754.T976.2.K82", "Pass"),
    ("2D X 3D", "KQ875.A97.32.K82", "4S"),
    ("2D X 3D", "K32.Q32.AQ2.J432", "3NT"),
    ("1H X 2H", "KJ75.976.32.A982", "2S"),
    ("1H X 2H", "K75.9763.32.A982", "Pass"),
    ("1H X 2H", "AQ75.976.32.AJ82", "3H"),
    ("2D X 3D 3S Pass", "K962.QJ5.AKQ.A95", "4S"),
    ("2D X 3D 3S Pass", "K962.QJ5.A3.A954", "Pass"),
    # Partner passed over their bid. Only extra strength acts again.
    ("2D X 3D Pass Pass", "K962.QJ5.AKQ.A95", "X"),
    ("2D X 3D Pass Pass", "AKQ962.A5.32.AK5", "3S"),
    ("2D X 3D Pass Pass", "KQ62.QJ52.2.A953", "Pass"),
    ("1H X 2H Pass Pass", "KQ62.Q5.AQ3.A954", "Pass"),
    ("2D X 3D Pass Pass X Pass", "J875.9763.32.982", "3S"),
    ("2D X 3D Pass Pass X Pass", "KJ75.Q976.32.Q82", "4S"),
])
def test_after_their_bid_over_our_double(auction, hand, call):
    assert _bid(hand, auction) == call


@pytest.mark.slow
def test_unlimited_bids_are_not_passed():
    """Below game a hand that has shown nothing does not pass partner's unlimited bid, unless
    the next opponent acted and partner has another turn. A hand that has shown its range can
    pass: partner knows it, and forces with a strong hand."""
    for game in _random_games(4000):
        state = bidding_state(game)
        while not state.contract.auction_complete:
            ps = state.next_to_act
            details = state.choices().best_call
            partner = ps.partner
            unlimited = (partner.public_summary.high_card_points or (0, 40))[1] >= 37
            if (
                details.call == PASS and ps.rho.passed and partner.bid is not None and unlimited
                and all(earlier.call == PASS for earlier in ps.calls)
            ):
                assert _is_game(partner.bid), game.deal.to_pbn(game.dealer)
            state.make_choice(details)


@pytest.mark.slow
def test_contested_auctions():
    """All four hands bid. What a call shows is true, every hand has a call, and after a game
    force the pair does not play below game."""
    contested = 0
    for game in _random_games(4000):
        state = bidding_state(game)
        calls = []
        while not state.contract.auction_complete:
            ps = state.next_to_act
            details = state.choices().best_call
            assert details is not None, (game.deal.to_pbn(game.dealer), calls)
            calls.append(str(details.call))
            state.make_choice(details)
            hand = game.deal[ps.direction]
            low, high = ps.public_summary.high_card_points or (0, 40)
            assert low <= hand.high_card_points() <= high, (hand, calls)
            for suit, count in hand.counts_by_suit().items():
                low, high = ps.public_summary.suits[suit].get_shape()
                assert low <= count <= high, (hand, calls)
        contract = state.contract
        if contract.bid is None:
            continue
        contested += all(any(details.call != PASS for ps in pair for details in ps.calls)
                         for pair in ((state.opener, state.opener.partner),
                                      (state.opener.lho, state.opener.rho)))
        for ps in (state.opener, state.opener.lho):
            if ps.pair_state.forced_to_game and contract.is_ours(ps.direction):
                assert _is_game(contract.bid), (game.deal.to_pbn(game.dealer), calls)
    assert contested > 1500


@pytest.mark.parametrize("auction, hand, call", [
    # The ask: from 31 points together, with a major that both have shown or partner just bid.
    ("1S Pass 2NT Pass 3S Pass", "KQ32.AK2.AK32.K2", "4NT"),
    ("1S Pass 2NT Pass 3S Pass", "KQ32.AK2.A432.K2", "4C"),
    ("1C Pass 1S Pass", "KQ2.AKQ2.AK2.K32", "4NT"),
    # The answers.
    ("1S Pass 2NT Pass 3S Pass 4NT Pass", "QJ432.KQ2.KQ3.32", "5C"),
    ("1S Pass 2NT Pass 3S Pass 4NT Pass", "AK432.A32.432.J2", "5C"),
    ("1S Pass 2NT Pass 3S Pass 4NT Pass", "KJ432.KQ2.KQ3.32", "5D"),
    ("1S Pass 2NT Pass 3S Pass 4NT Pass", "AJ432.A32.Q32.J2", "5H"),
    ("1S Pass 2NT Pass 3S Pass 4NT Pass", "AQ432.A32.J32.J2", "5S"),
    # ROPI and DOPI.
    ("1S Pass 2NT Pass 3S Pass 4NT X", "QJ432.KQ2.KQ3.32", "XX"),
    ("1S Pass 2NT Pass 3S Pass 4NT X", "KJ432.KQ2.KQ3.32", "Pass"),
    ("1S Pass 2NT Pass 3S Pass 4NT X", "AJ432.A32.Q32.J2", "5C"),
    ("1S Pass 2NT Pass 3S Pass 4NT X", "AQ432.A32.J32.J2", "5D"),
    ("1S Pass 2NT Pass 3S Pass 4NT X Pass Pass", "KQ92.AKQ.KQJ.Q32", "5S"),
    ("1S Pass 2NT Pass 3S Pass 4NT X Pass Pass", "AQ32.AK2.AQ32.Q2", "6S"),
    ("1S Pass 2NT Pass 3S Pass 4NT 5D", "QJ432.KQ2.KQ3.32", "X"),
    ("1S Pass 2NT Pass 3S Pass 4NT 5D", "KJ432.KQ2.KQ3.32", "Pass"),
    ("1S Pass 2NT Pass 3S Pass 4NT 5D", "AJ432.A32.Q32.J2", "5H"),
    ("1S Pass 2NT Pass 3S Pass 4NT 5D", "AQ432.A32.J32.J2", "5S"),
    ("1S Pass 2NT Pass 3S Pass 4NT 5D Pass Pass", "KQ92.AKQ.KQJ.Q32", "X"),
    ("1S Pass 2NT Pass 3S Pass 4NT 5D Pass Pass", "AQ32.AK2.AQ32.Q2", "6S"),
    # The queen ask, with four key cards.
    ("1S Pass 2NT Pass 3S Pass 4NT Pass 5D Pass", "AJ32.AK2.AQ32.Q2", "5H"),
    ("1S Pass 2NT Pass 3S Pass 4NT Pass 5D Pass 5H Pass", "KJ432.KQ2.KJ3.32", "5S"),
    ("1S Pass 2NT Pass 3S Pass 4NT Pass 5D Pass 5H Pass", "KQ432.KQ2.K43.32", "5NT"),
    ("1S Pass 2NT Pass 3S Pass 4NT Pass 5D Pass 5H Pass 5S Pass", "AJ32.AK2.AQ32.Q2", "Pass"),
    ("1S Pass 2NT Pass 3S Pass 4NT Pass 5D Pass 5H Pass 5NT Pass", "AJ32.AK2.AQ32.Q2", "6S"),
    ("1H Pass 2NT Pass 3H Pass 4NT Pass 5C Pass", "AK2.AK32.AKJ.432", "5D"),
    ("1H Pass 2NT Pass 3H Pass 4NT Pass 5C Pass 5D Pass 5H Pass", "AK2.AK32.AKJ.432", "Pass"),
    # Over 5D there is no room to ask below five hearts.
    ("1H Pass 2NT Pass 3H Pass 4NT Pass 5D Pass", "AK2.AJ32.AQ32.Q2", "6H"),
    # Two key cards missing, or one and the queen.
    ("1S Pass 2NT Pass 3S Pass 4NT Pass 5D Pass", "KQ92.AKQ.KQJ.Q32", "5S"),
    ("1S Pass 2NT Pass 3S Pass 4NT Pass 5D Pass", "AQ32.AK2.AQ32.Q2", "6S"),
    ("1S Pass 2NT Pass 3S Pass 4NT Pass 5H Pass", "K932.AK2.KQJ2.K2", "5S"),
    ("1S Pass 2NT Pass 3S Pass 4NT Pass 5H Pass", "KQ32.AK2.KQ32.K2", "6S"),
    ("1S Pass 2NT Pass 3S Pass 4NT Pass 5S Pass", "J932.AKQ.KQJ.KQ2", "Pass"),
    ("1H Pass 2NT Pass 3H Pass 4NT Pass 5H Pass", "K932.AKQ.KQJ.K32", "6H"),
    ("1H Pass 2NT Pass 3H Pass 4NT Pass 5H Pass", "AK2.J932.KQJ.KQ2", "Pass"),
    # All five and the queen, with 37 points.
    ("1S Pass 2NT Pass 3S Pass 4NT Pass 5D Pass", "AQ32.AKQ.AKQ2.A2", "7S"),
    ("1S Pass 2NT Pass 3S Pass 4NT Pass 5D Pass", "AJ32.AKQ.AKQ2.A2", "5H"),
    ("1S Pass 2NT Pass 3S Pass 4NT Pass 5D Pass 5H Pass 5NT Pass", "AJ32.AKQ.AKQ2.A2", "7S"),
    ("1S Pass 2NT Pass 3S Pass 4NT Pass 5D Pass 5S Pass", "KJ432.KQ2.KQ3.32", "Pass"),
    ("1S Pass 2NT Pass 3S Pass 4NT Pass 5D Pass 6S Pass", "KJ432.KQ2.KQ3.32", "Pass"),
])
def test_key_cards(auction, hand, call):
    assert _bid(hand, auction) == call


@pytest.mark.parametrize("auction, hand, call", [
    # Slams over 1NT are bid on points.
    ("1NT", "KQJ432.KQ2.KQ.32", "2H"),
    ("1NT", "KQ2.KQ.KQJ432.32", "4NT"),
    ("1NT 2H 2S", "KQJ432.KQ2.KQ.32", "4S"),
])
def test_slams_over_one_notrump(auction, hand, call):
    assert _bid(hand, _uncontested(auction)) == call


@pytest.mark.parametrize("auction, hand, call", [
    # The first one needs a possible slam, and shows the cheapest control.
    ("1S 2NT 3S", "KQ32.K32.K432.K2", "4S"),
    ("1S 2NT 3S", "KQ32.AK2.AQ32.32", "4D"),
    ("1S 2NT 3S", "AKQ2.AQ32.QJ32.2", "4C"),
    ("1H 2NT 3H", "K2.KQ32.AK32.K32", "3S"),
    ("1S 2NT 3C", "KQ32.K32.A432.32", "3D"),
    # The cheap ones are game tries, and promise nothing extra. Three of the major is nothing more.
    ("1S 2NT", "AQJ32.432.K32.Q2", "3D"),
    ("1S 2NT", "AQJ32.432.QJ2.Q2", "3S"),
    ("1S 2NT 3C", "KQ32.K32.QJ2.432", "3H"),
    ("1S 2NT 3C", "KQ32.QJ2.QJ2.432", "3S"),
    ("1S 2NT 3C 3S", "AQJ32.432.QJ2.K2", "Pass"),
    ("1S 2NT 3C 3S", "AQJ32.432.QJ2.A2", "4S"),
    ("1S 2NT 3C 3D 3H", "KQ32.J32.A432.J2", "4S"),
    ("1S 2NT 3C 3S", "AQJ32.432.J32.K2", "Pass"),
    ("1S 2NT 3C 3D", "AQJ32.432.Q32.K2", "3S"),
    ("1S 2NT 3C 3D 3S", "KQ32.J32.A432.J2", "Pass"),
    ("1S 2NT 3C 3D 3S", "KQ32.K32.K432.32", "4S"),
    ("1S 2NT 3C 3D", "AQJ32.A32.Q32.K2", "3H"),
    ("1S 2NT 3C", "KQ32.K32.A432.K2", "3D"),
    # 4NT needs a control in every suit.
    ("1S 2NT 3S", "AKQ2.AKQ.J32.K32", "4C"),
    # Partner shows a control too, or bids game if there is none or a suit is open.
    ("1S 2NT 3S 4C", "AJ432.K32.K32.32", "4D"),
    ("1S 2NT 3S 4C", "AJ432.K32.QJ2.32", "4H"),
    ("1S 2NT 3S 4C", "AKJ32.Q32.Q32.32", "4S"),
    ("1S 2NT 3S 4D", "AKJ32.K32.32.432", "4S"),
    ("1S 2NT 3S 4D", "AJ432.KQ2.432.K2", "4NT"),
    # With 31 points and every suit controlled either of them asks.
    ("1S 2NT 3S 4C 4H", "KQ32.AK2.32.AKQ2", "4S"),
    ("1S 2NT 3S 4C 4D", "KQ32.AK2.32.AKQ2", "4NT"),
    ("1S 2NT 3S 4C 4S", "AKQ2.AKQ.J32.K32", "Pass"),
    # After 1C.
    ("1C 1S 2S", "KQ432.A32.K32.32", "3D"),
])
def test_cue_bids(auction, hand, call):
    assert _bid(hand, _uncontested(auction)) == call
