"""The YAML answers to 1NT and 2NT bids still give what the Python rules gave that they
replaced. The data has two deals for each record and each name in the tables, that change when
it is broken; the start of the auction is forced, to reach the rare ones."""

import gzip
import json
from pathlib import Path

import pytest

from bridgit.api import bidding_state
from bridgit.model import PASS, Direction, Game, parse_call

DATA = Path(__file__).parent / "data" / "notrump.jsonl.gz"
with gzip.open(DATA, "rt", encoding="utf-8") as f:
    RECORDS = [json.loads(line) for line in f]


def _step(state, forced):
    ps = state.next_to_act
    choices = state.choices()
    descriptions = None
    if forced is not None:
        if forced in choices:
            descriptions = choices[forced].descriptions()
        state.make_call(forced)
    elif not ps.has_hand:
        state.make_call(PASS)
    else:
        details = choices.best_call or choices.pass_call()
        descriptions = details.descriptions()
        state.make_choice(details)
    details = ps.calls[-1]
    return {
        "call": str(details.call),
        "annotations": [str(a) for a in details.annotations],
        "descriptions": descriptions,
        "public": {str(d): state.positions[d].public_summary.to_dict() for d in Direction},
    }


@pytest.mark.parametrize("record", RECORDS, ids=lambda r: r["start"])
def test_same_as_before(record):
    state = bidding_state(Game.from_deal(record["deal"], "None"))
    start = [parse_call(call) for call in record["start"].split()]
    steps = []
    while not state.contract.auction_complete:
        steps.append(_step(state, start.pop(0) if start else None))
    # As JSON, where tuples are lists.
    assert json.loads(json.dumps(steps)) == json.loads(json.dumps(record["calls"]))
