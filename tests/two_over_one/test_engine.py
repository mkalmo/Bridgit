"""Python bids like C#: rules considered, outcomes, calls, notes and all the
information each call reveals."""

from pathlib import Path

import reference_data
from trace_python import first_difference

SAMPLE = reference_data.read(Path(__file__).parents[1] / "data" / "sample.jsonl.gz")


CORRECTED = {
    ("1D", "2C"), ("1H", "2C"), ("1H", "2D"), ("1S", "2C"), ("1S", "2D"), ("1S", "2H"),
    ("1C", "1D"), ("1C", "1H"), ("1C", "1S"), ("1D", "1H"), ("1D", "1S"), ("1H", "1S"),
    ("1C", "1NT"), ("1D", "1NT"), ("1H", "1NT"), ("1S", "1NT"), ("1C", "2NT"), ("1D", "2NT"),
}


def _is_corrected(record):
    """Python has its own second bids after these responses."""
    calls = [step["call"] for step in record.get("steps", [])]
    while calls and calls[0] == "Pass":
        calls.pop(0)
    return len(calls) > 2 and (calls[0], calls[2]) in CORRECTED


def test_auctions_match():
    records = [r for r in SAMPLE if not _is_corrected(r)]
    assert len(records) > 250
    differences = [first_difference(r, len(r.get("steps", []))) for r in records]
    assert [d for d in differences if d] == []
