"""Creates reference data from the C# bidder.

    python tools/generate_reference.py sample           the committed sample
    python tools/generate_reference.py deals 10000 2000 random and biased deals
    python tools/generate_reference.py pbn              the C# PBN tests, and C#'s failures
    python tools/generate_reference.py games            the committed PBN games
"""

import argparse

import deals
import reference_data

SAMPLE = reference_data.ROOT / "tests" / "parity" / "data" / "sample.jsonl.gz"
GAMES = reference_data.ROOT / "tests" / "pbn" / "data" / "games.jsonl.gz"
NEW_FAILURES = reference_data.ROOT / "tests" / "pbn" / "data" / "new_failures.txt"
LARGE = reference_data.ROOT / "data"
PBN_SETS = {
    "TwoOverOneGameForce": "TestBridgeBidder/TwoOverOneGameForce",
    "New": "TestBridgeBidder/LCStandard/New",
}


def save(path, records):
    reference_data.write(path, records)
    errors = sum("error" in r for r in records)
    size = path.stat().st_size / 1e6
    print(f"{path.relative_to(reference_data.ROOT)}: {len(records)} records, {errors} errors, {size:.1f} MB")


def failures(records):
    """The PBN checks C# gets wrong: it suggests another call than the file has."""
    for record in records:
        auction = record["auction"].split()
        for i, (call, step) in enumerate(zip(auction, record["steps"])):
            if "suggested" in step and step["suggested"] != call:
                yield f"{record['id']} call {i + 1}: {step['suggested']} instead of {call}"


def games():
    """How C# reads every PBN file, without the bidding."""
    keys = ("event", "board", "deal", "vulnerable", "auction")
    directories = [*PBN_SETS.values(), "TestBridgeBidder/SAYC"]
    for directory in directories:
        name = directory.rsplit("/", 1)[1]
        for record in reference_data.bid_pbn(reference_data.REPO / directory):
            # A failed auction replay still leaves what C# read from the file.
            file = record["id"].split("#")[0]
            entry = {"file": f"{name}/{file}"}
            if "deal" in record:
                yield entry | {k: record[k] for k in keys}
            else:
                yield entry | {"error": record["error"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("sample")
    commands.add_parser("pbn")
    commands.add_parser("games")
    large = commands.add_parser("deals")
    large.add_argument("random", type=int)
    large.add_argument("biased", type=int)
    large.add_argument("--seed", type=int, default=2)
    args = parser.parse_args()

    if args.command == "sample":
        save(SAMPLE, reference_data.bid_deals(deals.random_deals(300) + deals.biased_deals(200)))
    elif args.command == "games":
        save(GAMES, list(games()))
    elif args.command == "pbn":
        for name, directory in PBN_SETS.items():
            records = reference_data.bid_pbn(reference_data.REPO / directory)
            save(LARGE / f"pbn-{name}.jsonl.gz", records)
            if name == "New":
                NEW_FAILURES.write_text("".join(f"{f}\n" for f in failures(records)), "utf-8")
    else:
        wanted = deals.random_deals(args.random, args.seed) + deals.biased_deals(args.biased, args.seed)
        save(LARGE / f"deals-{args.random}-{args.biased}-{args.seed}.jsonl.gz", reference_data.bid_deals(wanted))


if __name__ == "__main__":
    main()
