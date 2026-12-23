"""Checks the committed reference sample itself. Needs no Docker."""

from pathlib import Path

import pytest

import deals
import reference_data

SAMPLE = Path(__file__).parent / "data" / "sample.jsonl.gz"


@pytest.fixture(scope="module")
def records():
    return reference_data.read(SAMPLE)


def test_sample_holds_the_generated_deals(records):
    wanted = deals.random_deals(300) + deals.biased_deals(200)
    keys = ("id", "deal", "vulnerable")
    assert [{k: r[k] for k in keys} for r in records] == wanted


def test_every_deal_was_bid(records):
    assert [r["id"] for r in records if "error" in r] == []
    for record in records:
        calls = [s["call"] for s in record["steps"]]
        assert calls[-3:] == ["Pass"] * 3
        assert set(record["hands"]) == set("NESW")
