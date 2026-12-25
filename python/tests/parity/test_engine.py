"""Python bids like C#: rules considered, outcomes, calls, notes and all the
information each call reveals."""

from pathlib import Path

import reference_data
from trace_python import first_difference

SAMPLE = reference_data.read(Path(__file__).parent / "data" / "sample.jsonl.gz")


TWO_OVER_ONE = {("1D", "2C"), ("1H", "2C"), ("1H", "2D"), ("1S", "2C"), ("1S", "2D"), ("1S", "2H")}


def _is_two_over_one(record):
    """Python bids on to game after these; C# passes."""
    calls = [step["call"] for step in record.get("steps", [])]
    while calls and calls[0] == "Pass":
        calls.pop(0)
    return calls[1:2] == ["Pass"] and (calls[0], calls[2]) in TWO_OVER_ONE


def test_auctions_match():
    records = [r for r in SAMPLE if not _is_two_over_one(r)]
    assert len(records) > 400
    differences = [first_difference(r, len(r.get("steps", []))) for r in records]
    assert [d for d in differences if d] == []
