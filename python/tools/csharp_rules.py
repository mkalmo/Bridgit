"""The C# version of the rules that Python has corrected on purpose.

Comparisons with C# use these, so that everything else is still compared exactly.
"""

from contextlib import contextmanager

from bridgit.constraints import longer_than
from bridgit.systems.two_over_one import notrump, responses, tables
from bridgit.systems.yaml_rules import conditions

# No hand fits this, but the rule is in the descriptions of the bid. None is the suit bid.
conditions.WORDS["longer than itself"] = longer_than(None)

# (Id, Priority) -> the fields that differ, or None for a record that C# does not have.
_CHANGES = {
    # After Stayman and 2D C# has no bid for a strong hand.
    ("1NT-2C-2D-4C", 90): None,
    # After an overcall C# compares the higher new suit with itself, and so passes
    # with a longer lower suit.
    ("responder overcalled-lower new suit", 220): None,
    ("responder overcalled-higher new suit", 230): {
        "Condition": "they did not bid 1H & points 13+ & higher new suit 5-10 & longer than itself",
    },
    ("responder overcalled-higher new suit", 240): {
        "Condition": "they did not bid 1H & points 13+ & higher new suit 4-10 & lower new suit 0-3",
    },
}


def _change(records):
    changes = dict(_CHANGES)
    result = []
    for record in records:
        fields = changes.pop((record.get("Id"), record.get("Priority")), {})
        if fields is not None:
            result.append(record | fields)
    if changes:
        raise ValueError(f"The tables do not have these records: {list(changes)}")
    return result


_TABLES = tables.load(change=_change)


@contextmanager
def csharp_rules():
    corrected = notrump.TABLES
    notrump.TABLES = responses.TABLES = _TABLES
    try:
        yield
    finally:
        notrump.TABLES = responses.TABLES = corrected
