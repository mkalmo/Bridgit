"""Times the bidding of the deals in reference files, one at a time.

    python tools/speed.py data/deals-10000-2000-2.jsonl.gz
"""

import gc
import statistics
import sys
import time

import reference_data
from bridgit.api import bid_deal
from bridgit.model import Game
from bridgit.systems import DEFAULT, load_system


def main():
    # Reading the rules must not count against the first deal.
    load_system(DEFAULT)
    for path in sys.argv[1:]:
        records = reference_data.read(path)
        # Otherwise collections that walk the records count against the bidder.
        gc.collect()
        gc.freeze()
        times = []
        for record in records:
            start = time.perf_counter()
            bid_deal(Game.from_deal(record["deal"], record["vulnerable"]))
            times.append((time.perf_counter() - start) * 1000)
        cuts = statistics.quantiles(times, n=100)
        print(f"{path}: {len(times)} deals, median {statistics.median(times):.1f} ms, "
              f"99% under {cuts[98]:.1f} ms, slowest {max(times):.1f} ms")


if __name__ == "__main__":
    main()
