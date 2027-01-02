import pytest

dds3 = pytest.importorskip("dds3", reason="the solver is not in git")

from lead_data import STRAINS, lead_data, leader_cards  # noqa: E402


def test_leads_agree_with_the_double_dummy_table():
    records = list(lead_data(40, 1, "Rannaruutu"))
    assert records
    tables = dds3.calc_all_tables_pbn([r["deal"] for r in records])["tables"]
    for record, table in zip(records, tables, strict=True):
        assert list(record["tricks"]) == leader_cards(record)
        assert len(record["tricks"]) == 13
        declarer = "NESW".index(record["declarer"])
        made = table["res_table"][STRAINS.index(record["contract"][1])][declarer]
        assert max(record["tricks"].values()) == 13 - made
