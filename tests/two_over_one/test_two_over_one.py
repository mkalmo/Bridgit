"""A 2/1 response is forcing to game. The hands are from Larry Cohen's "Two-Over-One GF",
parts 10 and 11, https://www.larryco.com/bridge-articles/two-over-one-gf-part-11-responders-rebid
"""

import random

import pytest

from bridgit.api import bidding_state, suggest_bid
from bridgit.model import PASS, Direction, Game, Pair, Strain
from bridgit.systems import two_over_one

SYSTEM = "2-over-1"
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
    assert suggest_bid(f"N:- - {hand} -", "None", calls, SYSTEM) == call


@pytest.mark.parametrize("auction, hand, call", [
    # Responder's second bid is forcing too.
    ("1D 2C 2D 2NT", "K5.432.AQJ762.Q4", "3NT"),
    ("1S 2C 2D 2H", "AQ752.K964.K7.62", "4H"),
    ("1S 2C 2D 2S", "AQ752.84.KQ74.62", "4S"),
    ("1S 2C 2D 3NT", "AQ752.84.KQ74.62", "Pass"),
])
def test_openers_third_bid(auction, hand, call):
    calls = " Pass ".join(auction.split()) + " Pass"
    assert suggest_bid(f"N:{hand} - - -", "None", calls, SYSTEM) == call


def _is_game(bid):
    needed = 3 if bid.strain is Strain.NOTRUMP else 4 if bid.suit.is_major else 5
    return bid.level >= needed


@pytest.mark.slow
def test_never_stops_below_game():
    """With silent opponents, and responder not a passed hand."""
    rng = random.Random(1)
    count = 0
    stopped = []
    for _ in range(4000):
        game = Game()
        game.deal_random_hands(rng)
        state = bidding_state(game, system=two_over_one.SYSTEM)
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
    assert suggest_bid(f"N:{hand} - - -", "None", f"{opening} Pass 1NT Pass", SYSTEM) == call


@pytest.mark.parametrize("hand, call", [
    ("6.T432.Q54.AKJ64", "3C"),
    ("A52.QJ982.KT2.T9", "3S"),
    ("Q7.AQ62.9876.542", "2S"),
    ("T.QT98.KQT87.A82", "2NT"),
])
def test_responder_after_semi_forcing_notrump(hand, call):
    assert suggest_bid(f"N:- - {hand} -", "None", "1S Pass 1NT Pass 2C Pass", SYSTEM) == call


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
    assert suggest_bid(f"N:{hand} - - -", "None", calls, SYSTEM) == call


def _after(auction, hand, seat):
    calls = " Pass ".join(auction.split()) + " Pass"
    hands = {"opener": f"{hand} - - -", "responder": f"- - {hand} -"}[seat]
    return suggest_bid(f"N:{hands}", "None", calls, SYSTEM)


# The first four are from LC Opener Rebid.pbn.
@pytest.mark.parametrize("auction, hand, call", [
    ("1C 1S", "J.K65.A2.AKQ9865", "3NT"),
    ("1C 1S", "KJ82.AK3.872.Q52", "2S"),
    ("1D 1S", "A2.KQ2.AKJ62.J96", "2NT"),
    ("1C 1H", "K2.2.AQJ2.AQJ653", "2D"),
    # Too weak to reverse, but a new suit is forcing.
    ("1D 1S", "J2.AK63.KQ865.T2", "1NT"),
    ("1D 1S", "J.AK63.KQ865.T92", "2D"),
    ("1C 1S", "875.9764.Q.AKQT4", "2C"),
])
def test_openers_second_bid(auction, hand, call):
    assert _after(auction, hand, "opener") == call


@pytest.mark.parametrize("auction, hand, call", [
    # Sign off, invite, bid game.
    ("1D 1H 1NT", "J85.K976.54.AKJ6", "2NT"),
    ("1D 1H 1NT", "K95.K976.54.AKQ6", "3NT"),
    ("1D 1H 1NT", "K95.K976.54.K876", "Pass"),
    ("1C 1S 1NT", "KQT432.3.973.AJ4", "3S"),
    ("1C 1S 1NT", "KQT432.3.A73.AJ4", "4S"),
    ("1C 1S 1NT", "KQT43.32.973.J54", "Pass"),
    ("1C 1S 1NT", "KQT43.3.AQ73.K54", "3NT"),
    # A second suit is forcing.
    ("1H 1S 2C", "KQT43.3.AQ73.K54", "2D"),
    ("1H 1S 2C", "KQT4.92.9732.K54", "2H"),
    ("1H 1S 2C", "KQT4.Q92.A732.54", "3H"),
    ("1C 1H 2H", "K9.AQT7.J62.T932", "Pass"),
    ("1C 1H 2H", "K9.AQT7.Q62.T932", "3H"),
    ("1C 1H 2H", "K9.AQT7.K62.K932", "4H"),
    ("1C 1D 2D", "K9.QT7.KQ762.J32", "2NT"),
    # A reverse needs 8 points for game.
    ("1D 1S 2H", "KJ54.J5.876.QT43", "2NT"),
    ("1D 1S 2H", "KJ54.J5.K76.QT43", "3NT"),
    ("1D 1S 2H", "KJ5432.J5.876.T4", "2S"),
])
def test_responders_second_bid_after_one_level(auction, hand, call):
    assert _after(auction, hand, "responder") == call


@pytest.mark.parametrize("auction, hand, call", [
    ("1D 1H 1NT 2NT", "AQ8.J2.KQ762.J52", "3NT"),
    ("1D 1H 1NT 2NT", "AQ8.J2.KJ76.J952", "Pass"),
    ("1C 1S 1NT 2NT", "K85.A3.J54.AQJ32", "3S"),
    ("1C 1S 1NT 3S", "K8.A93.J54.AQJ32", "4S"),
    # 3NT is not taken out to a minor.
    ("1C 1D 1S 3NT", "KQT2.K8.T94.AT53", "Pass"),
    ("1C 1D 2D 3NT", "J53.432.KQJ.AQ86", "Pass"),
])
def test_openers_third_bid_after_one_level(auction, hand, call):
    assert _after(auction, hand, "opener") == call


@pytest.mark.slow
def test_opener_never_passes_a_new_suit():
    rng = random.Random(2)
    count = 0
    for _ in range(3000):
        game = Game()
        game.deal_random_hands(rng)
        state = bidding_state(game, system=two_over_one.SYSTEM)
        ours = []
        while len(ours) < 3 and not state.contract.auction_complete:
            if state.next_to_act.direction.pair is Pair.EW:
                state.make_call(PASS)
                continue
            choices = state.choices()
            details = choices.best_call or choices.pass_call()
            ours.append(str(details.call))
            state.make_choice(details)
        if ours[:2] in (["1C", "1D"], ["1C", "1H"], ["1C", "1S"], ["1D", "1H"], ["1D", "1S"],
                        ["1H", "1S"]) and len(ours) == 3:
            count += 1
            assert ours[2] != "Pass", game.deal.to_pbn(Direction.N)
    assert count > 100
