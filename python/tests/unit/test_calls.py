import pytest

from bridgit.model import DOUBLE, PASS, Bid, FormatError, Strain, Suit, parse_call


def test_strain_to_suit():
    assert [strain.suit for strain in Strain] == [*Suit, None]


def test_calls_are_shared_and_ordered():
    assert parse_call("1NT") is Bid(1, Strain.NOTRUMP)
    assert Bid(2, Suit.CLUBS) is Bid(2, Strain.CLUBS)
    assert parse_call("PASS") is PASS
    assert PASS < DOUBLE < Bid(1, Strain.CLUBS) < Bid(1, Strain.NOTRUMP) < Bid(2, Strain.CLUBS)


@pytest.mark.parametrize("text", ["", "0H", "8D", "1N", "pass", "Joker", "1NTX"])
def test_invalid_calls(text):
    with pytest.raises(FormatError):
        parse_call(text)


@pytest.mark.parametrize("bid, over, jump", [("1S", "1H", 0), ("2H", "1H", 0), ("2S", "1H", 1), ("1C", "2C", -1)])
def test_jump_over(bid, over, jump):
    assert parse_call(bid).jump_over(parse_call(over)) == jump
