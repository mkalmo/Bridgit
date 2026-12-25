"""A 2/1 response is forcing to game. The hands are from Larry Cohen's "Two-Over-One GF",
parts 10 and 11, https://www.larryco.com/bridge-articles/two-over-one-gf-part-11-responders-rebid
"""

import random

import pytest

from bridgit.api import bidding_state, suggest_bid
from bridgit.model import PASS, Direction, Game, Pair, Strain

TWO_OVER_ONE = {"1D 2C", "1H 2C", "1H 2D", "1S 2C", "1S 2D", "1S 2H"}


@pytest.mark.parametrize("auction, hand, call", [
    ("1S 2C 2D", "K8.KJ7.K87.AJT87", "2NT"),
    ("1S 2C 2D", "Q7.876.K2.AQJT92", "3C"),
    ("1S 2C 2D", "Q2.AQJ3.Q2.A7654", "2H"),
    ("1S 2C 2D", "K32.A54.A2.KQJ87", "2S"),
    ("1S 2C 2D", "5.A2.KQ43.A76542", "3D"),
    ("1S 2C 2D", "87.KJ5.KJ7.AJ764", "3NT"),
    ("1H 2D 2H", "43.AQ2.AQJ86.QJ4", "3H"),
    ("1H 2D 2H", "KQ76.2.KQJ876.A2", "2S"),
    ("1D 2C 2D", "AK65.K2.32.AK764", "2S"),
    ("1D 2C 2D", "KQ.J76.A.KQJT932", "3C"),
    ("1D 2C 2D", "AQ.87.KJ87.AQJ76", "3D"),
    ("1D 2C 2D", "QJ4.QJ4.87.AKQ42", "2NT"),
])
def test_responders_second_bid(auction, hand, call):
    calls = " Pass ".join(auction.split()) + " Pass"
    assert suggest_bid(f"N:- - {hand} -", "None", calls) == call


@pytest.mark.parametrize("auction, hand, call", [
    # Responder's second bid is forcing too.
    ("1D 2C 2D 2NT", "K5.432.AQJ762.Q4", "3NT"),
    ("1S 2C 2D 2H", "AQ752.K964.K7.62", "4H"),
    ("1S 2C 2D 2S", "AQ752.84.KQ74.62", "4S"),
    ("1S 2C 2D 3NT", "AQ752.84.KQ74.62", "Pass"),
])
def test_openers_third_bid(auction, hand, call):
    calls = " Pass ".join(auction.split()) + " Pass"
    assert suggest_bid(f"N:{hand} - - -", "None", calls) == call


def _is_game(bid):
    needed = 3 if bid.strain is Strain.NOTRUMP else 4 if bid.suit.is_major else 5
    return bid.level >= needed


def test_never_stops_below_game():
    """With silent opponents, and responder not a passed hand."""
    rng = random.Random(1)
    count = 0
    stopped = []
    for _ in range(4000):
        game = Game()
        game.deal_random_hands(rng)
        state = bidding_state(game)
        ours = []
        while not state.contract.auction_complete:
            if state.next_to_act.direction.pair is Pair.EW:
                state.make_call(PASS)
                continue
            choices = state.choices()
            details = choices.best_call or choices.pass_call()
            ours.append(str(details.call))
            state.make_choice(details)
            if len(ours) == 2 and " ".join(ours) not in TWO_OVER_ONE:
                break
        else:
            if len(ours) > 2:
                count += 1
                if not _is_game(state.contract.bid):
                    stopped.append((game.deal.to_pbn(Direction.N), ours))
    assert count > 50
    assert stopped == []
