"""How two pieces of knowledge about a hand are put together.

A range is a (min, max) tuple and a set of possible counts is a frozenset.
None always means "nothing known".
"""

from enum import Enum


class CombineRule(Enum):
    SHOW = 1  # Either may hold: widen. Unknown is ignored.
    COMMON_ONLY = 2  # Widen, but unknown on either side gives unknown.
    MERGE = 3  # Both hold: narrow. Unknown is ignored.


def combine_range(a, b, rule):
    if a is None or b is None:
        if rule is CombineRule.COMMON_ONLY:
            return None
        return b if a is None else a
    if rule is CombineRule.MERGE:
        return max(a[0], b[0]), min(a[1], b[1])
    return min(a[0], b[0]), max(a[1], b[1])


def combine_value(a, b, rule):
    """For a single fact (a bool or an int). The first one known wins."""
    if a is None or b is None:
        if rule is CombineRule.COMMON_ONLY:
            return None
        return b if a is None else a
    return a


def combine_set(a, b, rule):
    if a is None or b is None:
        if rule is CombineRule.COMMON_ONLY:
            return None
        return b if a is None else a
    return a & b if rule is CombineRule.MERGE else a | b
