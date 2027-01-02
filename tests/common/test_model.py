"""The model agrees with C# on the reference sample."""

from pathlib import Path

import reference_data
from bridgit.inference import evaluate
from bridgit.model import ContractState, Direction, Game, parse_call

SAMPLE = reference_data.read(Path(__file__).parents[1] / "data" / "sample.jsonl.gz")


def test_hands():
    for record in SAMPLE:
        game = Game.from_deal(record["deal"], record["vulnerable"])
        for direction in Direction:
            hand, wanted = game.deal[direction], record["hands"][str(direction)]
            assert [hand.high_card_points()] * 2 == wanted["hcp"], record["id"]
            for suit, count in hand.counts_by_suit().items():
                assert [count] * 2 == wanted[suit.name.title()]["shape"], record["id"]


def test_auctions_are_legal_and_complete():
    for record in SAMPLE:
        game = Game.from_deal(record["deal"], record["vulnerable"])
        calls = [parse_call(step["call"]) for step in record["steps"]]
        assert ContractState.from_calls(game.dealer, calls).auction_complete, record["id"]


def test_evaluated_hands():
    for record in SAMPLE:
        game = Game.from_deal(record["deal"], record["vulnerable"])
        for direction in Direction:
            summary = evaluate(game.deal[direction])
            assert summary.to_dict() == record["hands"][str(direction)], (record["id"], direction)
