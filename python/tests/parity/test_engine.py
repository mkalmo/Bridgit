"""Python bids like C#: rules considered, outcomes, calls, notes and all the
information each call reveals. So far for openings and uncontested 1NT auctions."""

from pathlib import Path

import reference_data
from scope import ported_steps
from trace_python import first_difference

SAMPLE = reference_data.read(Path(__file__).parent / "data" / "sample.jsonl.gz")


def test_openings_and_1nt_auctions():
    differences = [first_difference(r, ported_steps(r)) for r in SAMPLE]
    assert [d for d in differences if d] == []
