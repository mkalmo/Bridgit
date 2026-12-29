"""Rannaruutu, as defined in Rannaruutu.md."""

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
    ("1H Pass", "432.K32.KJ32.Q32", "2H"),
    ("1H Pass", "K2.K432.KJ32.A32", "4H"),
    ("1H Pass", "K432.32.KJ32.432", "1S"),
    ("1S Pass", "32.K432.KJ32.432", "1NT"),
    ("1S Pass", "32.32.AQJ32.K432", "2D"),
    ("1NT Pass", "K32.432.KQ32.K32", "3NT"),
    ("1NT Pass", "432.432.K432.432", "Pass"),
    # Length and shortness do not count.
    ("1H Pass", "2.J5432.K5432.Q2", "2H"),
    ("1H Pass 2H Pass", "32.AKJ32.KQ32.32", "Pass"),
    ("1H Pass 2H Pass", "K2.AKJ32.KQ32.32", "3H"),
    ("1H Pass 3H Pass", "K2.AKJ32.KQ32.32", "4H"),
    ("1H", "KQ432.32.A432.32", "1S"),
    # 1C is forcing, but not over an overcall.
    ("1C Pass", "432.5432.432.432", "1H"),
    ("1C Pass", "432.432.432.5432", "1NT"),
    ("1C 1S", "432.5432.432.432", "Pass"),
])
def test_fallback(auction, hand, call):
    assert _bid(hand, auction) == call


def test_whole_auctions():
    strong = 0
    for game in _random_games(1500):
        calls = [details.call for details in bid_deal(game)]
        opening = next((i for i, call in enumerate(calls) if call != PASS), None)
        if opening is not None and calls[opening] == Bid(1, Suit.CLUBS):
            strong += 1
            assert calls[opening + 1] != PASS or calls[opening + 2] != PASS
    assert strong > 50
