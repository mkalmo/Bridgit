"""What the bidding of a system costs, on random deals with silent opponents.

    python tools/weak_points.py --points 25-28 --count 3000 --out data/weak.jsonl
    python tools/weak_points.py --points 25-28 --system 2-over-1

The hands of North-South are kept and those of East-West are dealt again a number of times. The
contract is compared with the one that scores best on average over these layouts, so luck and the
view of all four hands count for less. The cost is in IMPs per deal, the mean of both
vulnerabilities. Who declares is not looked at: tricks are the mean of North and South.

Solving is slow, so the tricks are kept in data/ as they are found. A run that was stopped goes on
from there, and another system is measured on the same deals without solving them again.

It needs the double-dummy solver dds3 in tools/dds3, which is not in git.
"""

import argparse
import json
import os
import random
from bisect import bisect_right
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import dds3
from game_rate import _bid, _range

from bridgit.model import Direction, Game, Pair
from bridgit.systems import DEFAULT, NAMES

STRAINS = "SHDCN"
IMPS = (20, 50, 90, 130, 170, 220, 270, 320, 370, 430, 500, 600, 750, 900, 1100, 1300, 1500,
        1750, 2000, 2250, 2500, 3000, 3500, 4000)
CONTRACTS = [None] + [(level, strain) for level in range(1, 8) for strain in range(5)]
DATA = Path(__file__).parent.parent / "data"


def score(contract, tricks, vulnerable):
    """Undoubled."""
    if contract is None:
        return 0
    level, strain = contract
    over = tricks - 6 - level
    if over < 0:
        return over * (100 if vulnerable else 50)
    trick = 20 if strain in (2, 3) else 30
    below = trick * level + (10 if strain == 4 else 0)
    bonus = 50 if below < 100 else 500 if vulnerable else 300
    if level >= 6:
        bonus += (level - 5) * (750 if vulnerable else 500)
    return below + bonus + trick * over


def imps(difference):
    return bisect_right(IMPS, abs(difference)) * (1 if difference > 0 else -1)


def deals(points, count, seed):
    rng = random.Random(seed)
    found = 0
    while found < count:
        game = Game()
        game.deal_random_hands(rng)
        ours = sum(game.deal[d].high_card_points() for d in (Direction.N, Direction.S))
        if points[0] <= ours <= points[1]:
            game.dealer = Direction(rng.randrange(4))
            found += 1
            yield game, ours


def bid(task):
    text, dealer, system = task
    game = Game.from_deal(text, "None")
    game.dealer = Direction(dealer)
    game.bid_system_ns = game.bid_system_ew = system
    contract, calls = _bid(game, opponents=False)
    if contract.bid is None or contract.declarer.pair is Pair.EW:
        return None, calls
    suit = contract.bid.suit
    strain = 4 if suit is None else STRAINS.index(suit.name[0])
    return (contract.bid.level, strain), calls


def layouts(text, count, rng):
    """The deal with East and West dealt again."""
    north, east, south, west = (hand.split(".") for hand in text[2:].split())
    cards = [(suit, rank) for hand in (east, west) for suit in range(4) for rank in hand[suit]]
    for _ in range(count):
        rng.shuffle(cards)
        hands = [[
            "".join(r for r in "AKQJT98765432" if (suit, r) in part) for suit in range(4)
        ] for part in (set(cards[:13]), set(cards[13:]))]
        yield "N:" + " ".join(".".join(h) for h in (north, hands[0], south, hands[1]))


def solve(boards, threads):
    # North is 0 and South 2. Kept doubled, so that the mean stays whole.
    return [[row[0] + row[2] for row in table["res_table"]]
            for table in dds3.calc_all_tables_pbn(boards, max_threads=threads)["tables"]]


def all_tricks(found, args):
    """For every deal the tricks of its layouts, from the file if they are there."""
    path = DATA / f"tricks-{args.points[0]}-{args.points[1]}-{args.layouts}-{args.seed}.jsonl"
    known = {}
    if path.exists():
        text = path.read_text()
        whole = text[:text.rfind("\n") + 1]
        if whole != text:
            # The last line was cut off when the run was stopped.
            path.write_text(whole)
        known = dict(json.loads(line) for line in whole.splitlines())
    with open(path, "a") as file:
        for i, (deal, _, _) in enumerate(found):
            if deal not in known:
                rng = random.Random(f"{args.seed}:{i}")
                known[deal] = solve(list(layouts(deal, args.layouts, rng)), args.threads)
                file.write(json.dumps([deal, known[deal]]) + "\n")
                file.flush()
                os.fsync(file.fileno())
                if len(known) % 100 == 0:
                    print(f"{len(known)} deals solved", flush=True)
    return [known[deal] for deal, _, _ in found]


def _layout_scores(contract, tricks):
    """Both vulnerabilities for every layout, and the mean of North and South."""
    result = []
    for table in tricks:
        double = 0 if contract is None else table[contract[1]]
        halves = (double // 2, double - double // 2)
        result.append([sum(score(contract, t, v) for t in halves) / 2 for v in (False, True)])
    return result


def judge(contract, tricks):
    scores = {c: _layout_scores(c, tricks) for c in CONTRACTS}
    means = {c: sum(sum(pair) for pair in rows) for c, rows in scores.items()}
    best = max(CONTRACTS, key=means.get)
    ours, theirs = scores[contract], scores[best]
    cost = sum(imps(b - a) for x, y in zip(ours, theirs, strict=True)
               for a, b in zip(x, y, strict=True)) / (2 * len(tricks))

    def makes(c):
        return 1.0 if c is None else sum(
            (t[c[1]] // 2 >= 6 + c[0]) + ((t[c[1]] + 1) // 2 >= 6 + c[0]) for t in tricks
        ) / (2 * len(tricks))
    return best, cost, makes(contract), makes(best)


def name(contract):
    return "Pass" if contract is None else f"{contract[0]}{STRAINS[contract[1]]}"


def rank(contract):
    """0 below game, 1 game, 2 small slam, 3 grand slam."""
    if contract is None:
        return 0
    level, strain = contract
    if level >= 6:
        return level - 4
    return int(level >= (5 if strain in (2, 3) else 3 if strain == 4 else 4))


def kind(ours, best):
    if ours == best:
        return "best contract"
    a, b = rank(ours), rank(best)
    if a != b:
        if b == 0:
            return "game or slam, partscore is better" if a else ""
        if b >= 2 and a < b:
            return "missed slam"
        return "missed game" if a < b else "slam too high"
    if a == 1:
        major = [c is not None and c[1] < 2 for c in (ours, best)]
        if ours[1] == best[1]:
            return "same strain, wrong level"
        if ours[1] == 4:
            return "3NT, a suit game is better" if best[1] != 4 else ""
        if best[1] == 4:
            return "major game, no-trump is better" if major[0] else "minor game, 3NT is better"
        return "wrong suit for game"
    return "wrong partscore" if a == 0 else "wrong slam"


def ours_only(calls, dealer):
    """The calls of North-South, without passes before the opening."""
    calls = calls.split()
    own = [c for i, c in enumerate(calls) if (dealer + i) % 2 == 0]
    while own and own[0] == "Pass":
        own.pop(0)
    while own and own[-1] == "Pass":
        own.pop()
    return own


def report(rows, title, key, least=1, top=40):
    groups = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    ranked = sorted(groups.items(), key=lambda g: -sum(r["cost"] for r in g[1]))
    print(f"\n{title:44} deals  IMPs each  share of cost")
    total = sum(r["cost"] for r in rows) or 1
    for label, group in ranked[:top]:
        cost = sum(r["cost"] for r in group)
        if len(group) >= least:
            print(f"{label:44} {len(group):5}  {cost / len(group):9.2f}  {cost / total:6.1%}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--points", type=_range, required=True, help="for example 25-28")
    parser.add_argument("--system", default=DEFAULT, choices=NAMES)
    parser.add_argument("--count", type=int, default=1000)
    parser.add_argument("--layouts", type=int, default=16)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--out", help="write every deal here, as JSON lines")
    args = parser.parse_args()

    found = [(g.deal.to_pbn(Direction.N), int(g.dealer), p)
             for g, p in deals(args.points, args.count, args.seed)]
    with Pool(args.threads) as pool:
        results = pool.map(bid, [(d, s, args.system) for d, s, _ in found], chunksize=20)
    tricks = all_tricks(found, args)
    rows = []
    for (deal, dealer, points), (contract, calls), layout_tricks in zip(
            found, results, tricks, strict=True):
        best, cost, ours_make, best_make = judge(contract, layout_tricks)
        rows.append({
            "deal": deal, "dealer": "NESW"[dealer], "points": points,
            "auction": " ".join(ours_only(calls, dealer)), "contract": name(contract),
            "best": name(best), "cost": round(cost, 3), "makes": round(ours_make, 2),
            "best_makes": round(best_make, 2), "kind": kind(contract, best),
        })
    if args.out:
        with open(args.out, "w") as file:
            file.writelines(json.dumps(row) + "\n" for row in rows)
    print(f"{args.system}: {sum(r['cost'] for r in rows) / len(rows):.2f} IMPs per deal, "
          f"{len(rows)} deals")
    report(rows, "Kind", lambda r: r["kind"])
    report(rows, "Points", lambda r: str(r["points"]))
    report(rows, "Opening", lambda r: r["auction"].split(" ")[0] or "Passed out")
    report(rows, "First three calls", lambda r: " ".join(r["auction"].split()[:3]), least=5)


if __name__ == "__main__":
    main()
