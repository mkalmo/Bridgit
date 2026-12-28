import pytest

from bridgit.model import AuctionError, Contract, ContractState, Direction, FormatError, Strain, parse_call


def play(text, dealer=Direction.N):
    return ContractState.from_calls(dealer, [parse_call(t) for t in text.split()])


@pytest.mark.parametrize("auction, declarer", [
    ("1H Pass 2H", "N"),
    ("Pass Pass 1H Pass 2H", "S"),
    # East names hearts first, then North bids them: North declares for NS.
    ("Pass 1H 2H", "S"),
    ("Pass 1H 2H 3H", "E"),
    ("1C 1H Pass Pass 2H", "N"),
])
def test_declarer(auction, declarer):
    assert str(play(auction).declarer) == declarer


@pytest.mark.parametrize("text", ["Pass", "1C", "7NT", "4SX", "3NTXX"])
def test_contract_text_round_trips(text):
    assert str(Contract.parse(text)) == text


@pytest.mark.parametrize("text", ["", "1", "X", "1CY", "8C"])
def test_invalid_contract(text):
    with pytest.raises(FormatError):
        Contract.parse(text)


def test_next_available_bid():
    contract = play("1H")
    assert str(contract.next_available_bid(Strain.SPADES)) == "1S"
    assert str(contract.next_available_bid(Strain.HEARTS)) == "2H"
    assert play("7NT").next_available_bid(Strain.CLUBS) is None
    assert ContractState().next_available_bid(Strain.CLUBS) is None


def test_auction_ends():
    assert play("Pass Pass Pass Pass").passed_out
    assert play("1H Pass Pass").pass_ends_auction
    assert play("1H 7NT X XX").auction_complete
    with pytest.raises(AuctionError):
        play("1H 7NT X XX Pass")


def test_double_before_any_bid_is_allowed():
    # C# quirk, see ContractState.call_error.
    assert play("X XX").calls_remaining == 3
