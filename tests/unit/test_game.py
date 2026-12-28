import pytest

from bridgit.model import DOUBLE, PASS, Direction, Game, Scoring, Vulnerable, clone, format_game, parse_call


def test_basic():
    game = Game()
    assert game.event is None
    assert game.vulnerable == Vulnerable.NONE
    assert game.dealer == Direction.N
    assert game.scoring == Scoring.MP
    assert game.deal[Direction.N] is None
    game.deal_random_hands()
    assert game.deal[Direction.N] is not None


def test_clone():
    game = Game()
    game.dealer = Direction.S
    game.vulnerable = Vulnerable.ALL
    game.event = "Test clone"
    game.board = 42
    game.deal_random_hands()
    game.auction.add(parse_call("1H"))
    copy = clone(game)
    assert format_game(copy) == format_game(game)
    copy.board = 45
    assert format_game(copy) != format_game(game)


@pytest.mark.parametrize("board, dealer, vulnerable", [
    (1, "N", "None"), (2, "E", "NS"), (3, "S", "EW"), (4, "W", "All"),
    (5, "N", "NS"), (6, "E", "EW"), (7, "S", "All"), (8, "W", "None"),
    (9, "N", "EW"), (13, "N", "All"), (14, "E", "None"), (17, "N", "None"),
    (18, "E", "NS"), (19, "S", "EW"), (20, "W", "All"), (21, "N", "NS"),
])
def test_standard_board(board, dealer, vulnerable):
    game = Game()
    game.set_standard_board(board)
    assert (str(game.dealer), str(game.vulnerable)) == (dealer, vulnerable)


def test_auction():
    game = Game()
    auction = game.auction
    for text in ("1H", "Pass", "Pass", "Pass"):
        auction.add(parse_call(text))
    assert auction.calls == [parse_call("1H"), PASS, PASS, PASS]
    assert not any(c.has_note for c in auction)
    auction[0].note = "Note 1"
    auction[2].note = "Note 2"
    assert [c.has_note for c in auction] == [True, False, True, False]

    assert auction.is_valid(game.dealer)
    for index, call, valid in [(2, DOUBLE, False), (2, parse_call("2H"), True),
                               (1, parse_call("3NT"), False), (2, PASS, True)]:
        auction[index].call = call
        assert auction.is_valid(game.dealer) == valid


def test_auction_text():
    game = Game()
    game.auction.parse("1H =1= $2 Pass 2H Pass Pass +")
    assert len(game.auction) == 5
    game.auction[0].note = game.auction[2].note = "Alert: x"
    assert game.auction.to_pbn(game.dealer) == (
        '[Auction "N"]\n1H =1= Pass 2H =1= Pass\nPass +\n[Note "1:Alert: x"]\n'
    )


def test_update_contract_from_auction():
    game = Game()
    game.auction.parse("1H Pass 2H X Pass Pass")
    game.update_contract_from_auction()
    assert game.contract is None
    game.auction.add(PASS)
    game.update_contract_from_auction()
    assert (str(game.contract), game.declarer) == ("2HX", Direction.N)
