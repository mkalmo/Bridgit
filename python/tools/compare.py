"""Compares Python with reference data, on the part that is ported.

    python tools/compare.py data/deals-10000-2000-2.jsonl.gz ...
"""

import collections
import sys

import reference_data
from scope import ported_steps
from trace_python import first_difference


def main():
    for path in sys.argv[1:]:
        records = reference_data.read(path)
        deals = steps = failures = 0
        kinds = collections.Counter()
        examples = []
        for record in records:
            count = ported_steps(record)
            if not count:
                continue
            deals += 1
            steps += count
            try:
                difference = first_difference(record, count)
            except Exception as error:  # Reported with the deal that caused it.
                difference = f"{record['id']}: {type(error).__name__}: {error}"
            if difference:
                failures += 1
                kind = difference.split(":")[0].split(" ")[-1]
                kinds[kind] += 1
                if kinds[kind] <= 3:
                    examples.append(difference)
        print(f"{path}: {deals - failures} of {deals} deals match ({steps} calls)")
        for line in examples:
            print("  ", line[:600])


if __name__ == "__main__":
    main()
