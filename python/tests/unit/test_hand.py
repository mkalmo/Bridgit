from bridgit.model import Hand, Suit


def test_basic():
    hand = Hand.parse("AKQ.654.543.AKQJ")
    assert hand.high_card_points() == 19
    assert hand.is_balanced
    assert hand.is_4333
    assert hand.counts_by_suit()[Suit.CLUBS] == 4
    assert hand.losers() == 6
    assert hand.losers(Suit.SPADES) == 0


def test_text_is_sorted_and_round_trips():
    assert str(Hand.parse("QAK.456.345.JQKA")) == "AKQ.654.543.AKQJ"
    assert str(Hand.parse("AKQJT98765432...")) == "AKQJT98765432..."
    assert Hand.parse("-") is None


def test_shape_and_suit_strength():
    hand = Hand.parse("AQ432.KJT.32.987")
    assert hand.length_points() == 1
    assert hand.high_card_points(Suit.SPADES) == 6
    assert hand.is_good_suit(Suit.SPADES)
    assert not hand.is_good_suit(Suit.CLUBS)
    assert hand.is_balanced
    assert not hand.is_4333
    assert not Hand.parse("AKQJT98765432...").is_balanced
