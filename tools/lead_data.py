"""Data for assessing opening leads: random deals, their auctions, and the tricks of every lead.

    python tools/lead_data.py --count 10000 --seed 1

Writes data/leads-<system>-<seed>.jsonl, one deal per line. "tricks" has, for each card of the
opening leader, the tricks that the defence takes after that lead when everyone sees all four
hands. The correct leads are the cards with the most. Deals that are passed out are left out.

It needs the double-dummy solver dds3 in tools/dds3, which is not in git.
"""

import argparse
import json
from multiprocessing import Pool
from pathlib import Path

import dds3
from deals import SEATS, SUITS, random_deals

from bridgit.api import full_auction
from bridgit.model import Direction, parse_call
from bridgit.model.contract import ContractState
from bridgit.systems import DEFAULT, NAMES

DATA = Path(__file__).parent.parent / "data"
BATCH = 100
RANKS = {rank: n for n, rank in enumerate("23456789TJQKA", 2)}
STRAINS = "SHDCN"


def bid(task):
    """The record of a deal without its tricks, or None if it is passed out."""
    deal, system = task
    auction = [made["call"] for made in full_auction(deal["deal"], deal["vulnerable"], system)]
    dealer = Direction(SEATS.index(deal["deal"][0]))
    contract = ContractState.from_calls(dealer, [parse_call(call) for call in auction])
    if contract.passed_out:
        return None
    return deal | {
        "system": system,
        "auction": auction,
        "contract": str(contract),
        "declarer": str(contract.declarer),
        "leader": str(contract.declarer.lho),
    }


def leader_cards(record):
    """The leader's cards, such as "SK", from spades down and from the highest."""
    hands = record["deal"][2:].split()
    hand = hands[(SEATS.index(record["leader"]) - SEATS.index(record["deal"][0])) % 4]
    return [suit + rank for suit, ranks in zip(SUITS, hand.split(".")) for rank in ranks]


def lead_tricks(records):
    """For each record the tricks of the defence after every lead."""
    solved = dds3.solve_all_boards_pbn([{
        "remain_cards": record["deal"],
        "trump": STRAINS.index(record["contract"][1]),
        "first": SEATS.index(record["leader"]),
        "solutions": 3,
    } for record in records])
    result = []
    for record, board in zip(records, solved, strict=True):
        found = {}
        for i in range(board["cards"]):
            suit, equals = SUITS[board["suit"][i]], board["equals"][i]
            for rank, n in RANKS.items():
                # Equal lower cards are bits of `equals`.
                if n == board["rank"][i] or equals >> n & 1:
                    found[suit + rank] = board["score"][i]
        cards = leader_cards(record)
        if len(cards) != 13 or set(found) != set(cards):
            raise ValueError(f"{record['id']}: dds3 gave {sorted(found)} for {cards}")
        result.append({card: found[card] for card in cards})
    return result


def lead_data(count, seed, system):
    with Pool() as pool:
        tasks = [(deal, system) for deal in random_deals(count, seed)]
        records = [r for r in pool.map(bid, tasks, chunksize=20) if r]
    for start in range(0, len(records), BATCH):
        batch = records[start:start + BATCH]
        for record, tricks in zip(batch, lead_tricks(batch), strict=True):
            yield record | {"tricks": tricks}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--count", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--system", default=DEFAULT, choices=NAMES)
    args = parser.parse_args()

    DATA.mkdir(exist_ok=True)
    path = DATA / f"leads-{args.system}-{args.seed}.jsonl"
    written = 0
    with open(path, "w", encoding="utf-8") as file:
        for record in lead_data(args.count, args.seed, args.system):
            file.write(json.dumps(record) + "\n")
            written += 1
            if written % 1000 == 0:
                print(f"{written} deals solved", flush=True)
    print(f"{path}: {written} deals, {args.count - written} passed out")


if __name__ == "__main__":
    main()
