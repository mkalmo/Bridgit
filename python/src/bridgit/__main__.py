"""The command line.

    python -m bridgit bid --deal "N:..." [--vulnerable NS]
    python -m bridgit batch < deals.jsonl > auctions.jsonl

`bid` prints what the C# bridgit command prints, without the board dump it adds
whenever no rule fits a hand.

`batch` reads one JSON object per line, {"id": ..., "deal": ..., "vulnerable": ...},
where only "deal" is required, and writes one line for each:
{"id", "deal", "vulnerable", "calls": [{"seat", "call", "annotations",
"descriptions"}]}, or {"id", "error"}.
"""

import argparse
import json
import sys

from bridgit.api import bid_calls
from bridgit.model import PBN_SUIT_ORDER, Auction, Direction, Game, Vulnerable
from bridgit.systems import two_over_one


def auction_calls(game):
    """One dict for every call of the auction."""
    for details in bid_calls(game):
        yield {
            "seat": str(details.position.direction),
            "call": str(details.call),
            "annotations": [str(a) for a in details.annotations],
            "descriptions": [", ".join(d) for d in details.descriptions()],
        }


def _holdings(hand):
    """The ranks of each suit, spades first."""
    return ["-"] * 4 if hand is None else str(hand).split(".")


def board_lines(game):
    """The four hands laid out as on a table, with their high card points."""
    north, east, south, west = (_holdings(game.deal[d]) for d in Direction)
    hcp = {
        d: " -" if hand is None else f"{hand.high_card_points():2}"
        for d, hand in game.deal.items()
    }
    n, e, s, w = (hcp[d] for d in Direction)
    symbols = [suit.symbol for suit in PBN_SUIT_ORDER]
    for symbol, ranks in zip(symbols, north):
        yield f"{'':10}{symbol}: {ranks:13}"
    for symbol, left, right in zip(symbols, west, east):
        yield f"{f' {symbol}: {left}':23}{symbol}: {right}"
    margins = ("", f"   {n}", f" {w}  {e}", f"   {s}")
    for margin, symbol, ranks in zip(margins, symbols, south):
        yield f"{margin:10}{symbol}: {ranks:13}"


def auction_lines(dealer, auction):
    """The auction in four columns, West first, followed by the notes."""
    yield "WEST  NORTH EAST  SOUTH "
    cells = [""] * ((dealer - Direction.W) % 4) + [str(a.call) for a in auction]
    for start in range(0, len(cells), 4):
        yield "".join(f"{cell:6}" for cell in cells[start : start + 4])
    if any(a.has_note for a in auction):
        yield ""
        for number, annotated in enumerate(auction, 1):
            if annotated.has_note:
                yield f"{number:2}: {annotated.note}"


def heading_lines(game):
    yield f"Board {game.board} - {game.event or ''}"
    yield f"{game.dealer} deals, {game.vulnerable} vulnerable"
    yield ""
    yield from board_lines(game)


def bid_report(game, system=two_over_one.SYSTEM):
    """The lines that `bid` prints, produced as the auction goes."""
    yield f"bid --deal {game.deal.to_pbn(game.dealer)}"
    yield from heading_lines(game)
    auction = Auction()
    for call in bid_calls(game, system):
        yield f"{call.position.direction}: {call.call}"
        notes = [str(a) for a in call.annotations]
        yield from (f"   {note}" for note in notes)
        yield from (f"      {', '.join(d)}" for d in call.descriptions())
        auction.add(call.call, ";".join(notes))
    yield from heading_lines(game)
    yield from auction_lines(game.dealer, auction)
    yield ""
    yield ""


def bid_record(line):
    """The output object for one line of batch input."""
    result = {"id": None}
    try:
        record = json.loads(line)
        if not isinstance(record, dict):
            raise ValueError("Expected a JSON object.")
        result["id"] = record.get("id")
        if "deal" not in record:
            raise ValueError('"deal" is missing.')
        vulnerable = record.get("vulnerable", str(Vulnerable.NONE))
        game = Game.from_deal(record["deal"], vulnerable)
        calls = list(auction_calls(game))
    # One bad deal must not end the batch.
    except Exception as error:
        return result | {"error": f"{type(error).__name__}: {error}"}
    return result | {"deal": record["deal"], "vulnerable": vulnerable, "calls": calls}


def _bid(args):
    try:
        game = Game.from_deal(args.deal, args.vulnerable)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    system = two_over_one.SYSTEM
    if args.rules == "yaml":
        from bridgit.systems import yaml_pilot  # It needs PyYAML.

        system = yaml_pilot.SYSTEM
    for line in bid_report(game, system):
        print(line)
    return 0


def _batch(args):
    status = 0
    for line in sys.stdin:
        if not line.strip():
            continue
        result = bid_record(line)
        if "error" in result:
            status = 1
        print(json.dumps(result, ensure_ascii=False, separators=(",", ":")), flush=True)
    return status


def main(argv=None):
    parser = argparse.ArgumentParser(prog="bridgit", description="Bridge bidding command line tool.")
    commands = parser.add_subparsers(required=True)

    bid = commands.add_parser("bid", help="bid the full auction of one deal")
    bid.add_argument("--deal", required=True, help="full deal in PBN format")
    bid.add_argument("--vulnerable", default=str(Vulnerable.NONE),
                     choices=[str(v) for v in Vulnerable])
    bid.add_argument("--rules", default="python", choices=["python", "yaml"],
                     help="yaml is a pilot: 1NT openings, and raises of a suit opening, overcalls")
    bid.set_defaults(run=_bid)

    batch = commands.add_parser("batch", help="deals as JSON lines in, auctions out")
    batch.set_defaults(run=_batch)

    args = parser.parse_args(argv)
    # The suit symbols must not depend on the locale.
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
