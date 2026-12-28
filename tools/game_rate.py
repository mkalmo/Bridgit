"""How often North-South reach game with a given strength, on random deals.

    python tools/game_rate.py --points 25-28              # no 8-card major fit
    python tools/game_rate.py --points 23-24 --major-fit
    python tools/game_rate.py --points 25-28 --opponents --misses 20
    python tools/game_rate.py --points 25-28 --system yaml-pilot

Points are high cards; --length adds a point for each card after the fourth in a suit.
"""

import argparse
import random
from collections import Counter

from bridgit.api import bidding_state
from bridgit.model import PASS, Direction, Game, Pair, Strain, Suit
from bridgit.systems import DEFAULT, NAMES


def _matches(game, args):
    north, south = game.deal[Direction.N], game.deal[Direction.S]
    points = north.high_card_points() + south.high_card_points()
    if args.length:
        points += north.length_points() + south.length_points()
    low, high = args.points
    if not low <= points <= high:
        return False
    fit = any(len(north.in_suit(s)) + len(south.in_suit(s)) >= 8
              for s in (Suit.HEARTS, Suit.SPADES))
    return fit == args.major_fit


def _bid(game, opponents):
    """The final contract and the calls."""
    state = bidding_state(game)
    calls = []
    while not state.contract.auction_complete:
        if not opponents and state.next_to_act.direction.pair is Pair.EW:
            calls.append("Pass")
            state.make_call(PASS)
            continue
        choices = state.choices()
        details = choices.best_call or choices.pass_call()
        calls.append(str(details.call))
        state.make_choice(details)
    return state.contract, " ".join(calls)


def _result(contract):
    bid = contract.bid
    if bid is None:
        return "passed out"
    if contract.declarer.pair is Pair.EW:
        return "opponents play"
    if bid.level >= 6:
        return "slam"
    if bid.strain is Strain.NOTRUMP:
        return "game in NT" if bid.level >= 3 else "partscore in NT"
    kind, needed = ("major", 4) if bid.suit.is_major else ("minor", 5)
    return f"{'game' if bid.level >= needed else 'partscore'} in a {kind}"


def _range(text):
    low, _, high = text.partition("-")
    return int(low), int(high or low)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--points", type=_range, required=True, help="for example 25-28")
    parser.add_argument("--major-fit", action="store_true", help="8+ cards in a major")
    parser.add_argument("--length", action="store_true", help="count length points too")
    parser.add_argument("--opponents", action="store_true", help="East-West bid too")
    parser.add_argument("--system", default=DEFAULT, choices=NAMES)
    parser.add_argument("--count", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--misses", type=int, default=0, help="print this many partscore auctions")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    results, misses = Counter(), []
    while results.total() < args.count:
        game = Game()
        game.deal_random_hands(rng)
        if not _matches(game, args):
            continue
        game.dealer = Direction(rng.randrange(4))
        game.bid_system_ns = game.bid_system_ew = args.system
        contract, calls = _bid(game, args.opponents)
        result = _result(contract)
        results[result] += 1
        if result.startswith("partscore"):
            misses.append(f"{game.deal.to_pbn(game.dealer)}  {calls}")
    for result, count in results.most_common():
        print(f"{result:20} {100 * count / args.count:5.1f}%")
    game_count = sum(n for r, n in results.items() if r.startswith(("game", "slam")))
    print(f"{'game or slam':20} {100 * game_count / args.count:5.1f}% of {args.count} deals")
    print(*misses[: args.misses], sep="\n")


if __name__ == "__main__":
    main()
