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


# From "One No Trump Semi-Forcing", https://www.bridgewebs.com/villages/1NT%20Semi-Forcing.pdf
# and Larry Cohen's https://www.larryco.com/bridge-articles/1nt-forcing
@pytest.mark.parametrize("opening, hand, call", [
    ("1S", "AQ942.2.JT5.KQ84", "2C"),
    ("1S", "AKQ94.2.AJT.KQ84", "3C"),
    ("1S", "AQ9742.2.JT.KQ84", "2C"),
    ("1S", "AKJ964.2.KJT.KJ8", "3S"),
    ("1S", "AK97542.2.QT.AQT", "4S"),
    ("1S", "KQJ942..964.AQT9", "2C"),
    ("1S", "KQ974.J3.J64.AQ7", "Pass"),
    ("1H", "KJ97.KQJ32.J6.Q7", "Pass"),
    ("1S", "AQ982.A52.QJ2.73", "Pass"),
    ("1S", "QJT652.A52.QJ2.A", "2S"),
    ("1S", "AKQ52.AKQT2.T52.", "3H"),
    ("1S", "AQJT542.AJ2.K2.3", "4S"),
    # A reverse shows extras.
    ("1H", "K543.KJ976.K.AK9", "2S"),
])
def test_opener_after_semi_forcing_notrump(opening, hand, call):
    assert suggest_bid(f"N:{hand} - - -", "None", f"{opening} Pass 1NT Pass") == call


@pytest.mark.parametrize("hand, call", [
    ("6.T432.Q54.AKJ64", "3C"),
    ("A52.QJ982.KT2.T9", "3S"),
    ("Q7.AQ62.9876.542", "2S"),
    ("T.QT98.KQT87.A82", "2NT"),
])
def test_responder_after_semi_forcing_notrump(hand, call):
    assert suggest_bid(f"N:- - {hand} -", "None", "1S Pass 1NT Pass 2C Pass") == call


@pytest.mark.parametrize("auction, hand, call", [
    ("1D 2NT", "AT8.QJT.AKJ94.32", "3NT"),
    ("1D 2NT", "AT8.Q95.KJ94.K32", "Pass"),
    ("1D 2NT", "A8.95.KQ9843.Q32", "3D"),
    ("1C 2NT", "876.KQ4.AK5.KT53", "3NT"),
    ("1S 1NT 2C 2NT", "AQ942.2.AJ5.KQ84", "3NT"),
    ("1S 1NT 2H 2NT", "AKQJ8.T9432..QJ5", "3H"),
    ("1S 1NT 2C 3S", "AQ942.2.JT5.KQ84", "Pass"),
    ("1S 1NT 2C 2S", "AQ942.2.AQ5.KQ84", "2NT"),
])
def test_opener_answers_an_invitation(auction, hand, call):
    calls = " Pass ".join(auction.split()) + " Pass"
    assert suggest_bid(f"N:{hand} - - -", "None", calls) == call
