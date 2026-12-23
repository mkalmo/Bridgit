"""Creates reference data from the C# bidder.

    python tools/generate_reference.py sample           the committed sample
    python tools/generate_reference.py deals 10000 2000 random and biased deals
    python tools/generate_reference.py pbn              the C# PBN tests
"""

import argparse

import deals
import reference_data

SAMPLE = reference_data.ROOT / "tests" / "parity" / "data" / "sample.jsonl.gz"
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


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("sample")
    commands.add_parser("pbn")
    large = commands.add_parser("deals")
    large.add_argument("random", type=int)
    large.add_argument("biased", type=int)
    large.add_argument("--seed", type=int, default=2)
    args = parser.parse_args()

    if args.command == "sample":
        save(SAMPLE, reference_data.bid_deals(deals.random_deals(300) + deals.biased_deals(200)))
    elif args.command == "pbn":
        for name, directory in PBN_SETS.items():
            save(LARGE / f"pbn-{name}.jsonl.gz", reference_data.bid_pbn(reference_data.REPO / directory))
    else:
        wanted = deals.random_deals(args.random, args.seed) + deals.biased_deals(args.biased, args.seed)
        save(LARGE / f"deals-{args.random}-{args.biased}-{args.seed}.jsonl.gz", reference_data.bid_deals(wanted))


if __name__ == "__main__":
    main()
