"""The C# version of the rules that Python has corrected on purpose.

Comparisons with C# use these, so that everything else is still compared exactly.
"""

from contextlib import contextmanager

from bridgit.constraints import longer_than, points, shape
from bridgit.engine import shows
from bridgit.systems.two_over_one import notrump, responses, tables

# After Stayman and 2D C# has no bid for a strong hand.
_TABLES = tables.load(leave_out={"1NT-2C-2D-4C"})


def _new_suits_over_overcall(lower, higher):
    game = points(responses.NEW_SUIT_2_LEVEL)
    return [
        shows(lower, shape(4), shape(higher.suit, 0, 4), game),
        shows(higher, shape(5, 10), longer_than(higher.suit), game),
        shows(higher, shape(4, 10), shape(lower.suit, 0, 3), game),
    ]


@contextmanager
def csharp_rules():
    corrected = responses.new_suits_over_overcall, notrump.TABLES
    responses.new_suits_over_overcall, notrump.TABLES = _new_suits_over_overcall, _TABLES
    try:
        yield
    finally:
        responses.new_suits_over_overcall, notrump.TABLES = corrected
