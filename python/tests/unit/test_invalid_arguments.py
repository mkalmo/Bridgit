"""The C# InvalidArguments tests. Its error rows go through SuggestBid, which parses
the deal and auction and then replays the calls, as load() does here."""

import pytest

from bridgit.api import suggest_bid
from bridgit.model import AuctionError, ContractState, FormatError, Game

DEAL = "N:872.KQJ95.AK.952 - 953.T42.QJ4.AQ73 -"


def load(deal, vulnerable, auction):
    game = Game.from_deal(deal, vulnerable)
    game.auction.parse(auction)
    ContractState.from_calls(game.dealer, game.auction.calls)
    return game


@pytest.mark.parametrize("deal, vulnerable", [(None, "NS"), ("N:872.KQJ95.AK.952 - - -", None)])
def test_null_arguments(deal, vulnerable):
    with pytest.raises(TypeError):
        load(deal, vulnerable, "")


@pytest.mark.parametrize("deal, vulnerable, auction", [
    ("X:872.KQJ95.AK.952 - - -", "NS", ""),
    ("N 872.KQJ95.AK.952 - - -", "NS", ""),
    ("N:72.KQJ95.AK.952 - - -", "NS", ""),
    ("N:872.KQJ95.AK952 - - -", "NS", ""),
    ("N:872.KQJ95.AK.952 - 853.T42.QJ4.AQ73 -", "NS", "1H Pass"),
    ("N:872.KQJ95.AK.952 - - -", "Somebody", ""),
    (DEAL, "NS", "0H Pass"),
    (DEAL, "NS", "1H 8D"),
    (DEAL, "NS", "1H Joker"),
], ids=["dealer X", "no colon", "too few cards", "three suits", "duplicate 8S",
        "vulnerable", "0H", "8D", "Joker"])
def test_invalid_format(deal, vulnerable, auction):
    with pytest.raises(FormatError):
        load(deal, vulnerable, auction)


@pytest.mark.parametrize("auction", [
    "1H 1D",
    "1H Pass X",
    "1H Pass 2H Pass Pass Pass Pass",
    "1H Pass XX",
    "1H 7NT X XX Pass",
], ids=["lower bid", "double partner", "too many passes", "redouble undoubled", "after 7NT XX"])
def test_invalid_auction(auction):
    with pytest.raises(AuctionError):
        load(DEAL, "NS", auction)


def test_suggest_bid():
    assert suggest_bid("N:872.KQJ95.AK.952 - - -", "NS", "") == "1H"


@pytest.mark.skip(reason="needs responses to 1H (phase 4)")
@pytest.mark.parametrize("expected, deal, auction", [
    ("2H", "N:872.KQJ95.AK.952 - 953.T42.QJ4.AQ73 -", "1H Pass"),
    ("2H", "N:- - 953.T42.QJ4.AQ73 -", "1H Pass"),
    ("Pass", "N:872.KQJ95.AK.952 - - -", "1H Pass 2H Pass"),
])
def test_suggest_response(expected, deal, auction):
    assert suggest_bid(deal, "NS", auction) == expected


def test_no_suggestion_without_a_hand():
    with pytest.raises(AuctionError):
        suggest_bid(DEAL.replace("953.T42.QJ4.AQ73", "-"), "NS", "1H")
