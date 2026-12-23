"""Python bids like C#: rules considered, outcomes, calls, notes and all the
information each call reveals."""

from pathlib import Path

import reference_data
from trace_python import first_difference

SAMPLE = reference_data.read(Path(__file__).parent / "data" / "sample.jsonl.gz")


def test_auctions_match():
    differences = [first_difference(r, len(r.get("steps", []))) for r in SAMPLE]
    assert [d for d in differences if d] == []
