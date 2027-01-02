import io
import json
from pathlib import Path

import pytest

from bridgit.__main__ import main

# What `bridgit bid` of the C# command line prints for this deal.
BID_OUTPUT = Path(__file__).parent / "data" / "bid_output.txt"
DEAL = "N:T963.QT7.A4.QJT7 J.AK62.KT652.532 AQ842.J4.98.K986 K75.9853.QJ73.A4"


def batch(monkeypatch, capsys, *lines):
    monkeypatch.setattr("sys.stdin", io.StringIO("".join(f"{line}\n" for line in lines)))
    status = main(["batch"])
    return status, [json.loads(line) for line in capsys.readouterr().out.splitlines()]


def test_bid_prints_what_csharp_prints(capsys):
    assert main(["bid", "--deal", DEAL, "--system", "2-over-1"]) == 0
    assert capsys.readouterr().out == BID_OUTPUT.read_text("utf-8")


def test_bid_with_unknown_hands(capsys):
    assert main(["bid", "--deal", "N:872.KQJ95.AK.952 - - -", "--vulnerable", "NS"]) == 0
    assert "N: 1H\n" in capsys.readouterr().out


def test_bid_rejects_a_bad_deal(capsys):
    assert main(["bid", "--deal", "N:nonsense"]) == 2
    assert capsys.readouterr().err.startswith("error: ")


def test_bid_rejects_unknown_vulnerability():
    with pytest.raises(SystemExit):
        main(["bid", "--deal", DEAL, "--vulnerable", "Both"])


def test_batch(monkeypatch, capsys):
    line = json.dumps({"id": 7, "deal": DEAL, "system": "2-over-1"})
    status, results = batch(monkeypatch, capsys, line, "")

    assert status == 0
    [result] = results
    assert (result["id"], result["deal"], result["vulnerable"]) == (7, DEAL, "None")
    assert [c["call"] for c in result["calls"]][:4] == ["Pass", "1D", "1S", "X"]
    assert result["calls"][0] == {
        "seat": "N", "call": "Pass", "annotations": [], "descriptions": ["0–11 points"],
    }
    assert result["calls"][3]["annotations"] == ["Convention: Negative Double"]


def test_batch_reports_errors_and_goes_on(monkeypatch, capsys):
    status, results = batch(
        monkeypatch, capsys,
        "not json",
        "[]",
        json.dumps({"id": "no deal"}),
        json.dumps({"id": "bad", "deal": DEAL, "vulnerable": "Both"}),
        json.dumps({"id": "good", "deal": DEAL, "vulnerable": "All"}),
    )

    assert status == 1
    assert [r["id"] for r in results] == [None, None, "no deal", "bad", "good"]
    assert all("error" in r for r in results[:4])
    assert results[4]["calls"]


WEAK_TWO = "N:KQJ985.72.954.62 - - -"


@pytest.mark.parametrize("args, call", [
    ([], "2S"), (["--system", "2-over-1"], "2S"),
])
def test_bid_with_a_system(capsys, args, call):
    assert main(["bid", "--deal", WEAK_TWO, *args]) == 0
    assert f"N: {call}\n" in capsys.readouterr().out


def test_bid_rejects_an_unknown_system():
    with pytest.raises(SystemExit):
        main(["bid", "--deal", DEAL, "--system", "Acol"])


def test_batch_with_a_system_for_each_deal(monkeypatch, capsys):
    status, results = batch(monkeypatch, capsys, *(
        json.dumps({"deal": WEAK_TWO, "system": system})
        for system in (None, "2-over-1", "Acol")
    ))

    assert status == 1
    assert [r["calls"][0]["call"] for r in results[:2]] == ["2S", "2S"]
    assert "Unknown bidding system Acol" in results[2]["error"]
