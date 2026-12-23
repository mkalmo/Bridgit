import check_cli

OUTPUT = """=== DEAL
bid --deal N:...
N: 2C
   Convention: Strong
      22+ points
E: Pass
ERROR:  No BestCall for call choices.
Auction so far...
          ♠: K5
E: Pass
S: Pass
Board 0 - 
"""


def test_parse_skips_the_dump_printed_when_no_rule_matches():
    assert check_cli.parse(OUTPUT) == [
        [
            ("N", "2C", ["Convention: Strong"], ["22+ points"]),
            ("E", "Pass", [], []),
            ("E", "Pass", [], []),
            ("S", "Pass", [], []),
        ]
    ]
