"""The kinds of constraint.

A static constraint depends only on the auction. A hand constraint also tests a
hand summary. A constraint that reveals something about the hand has
show(call, ps, summary). One that can be put into words has describe(call, ps),
which may return None.
"""

from bridgit.model import Bid


class Constraint:
    __slots__ = ()


class StaticConstraint(Constraint):
    __slots__ = ()

    def conforms(self, call, ps):
        raise NotImplementedError


class HandConstraint(Constraint):
    __slots__ = ()

    def conforms(self, call, ps, hs):
        raise NotImplementedError


class SimpleStaticConstraint(StaticConstraint):
    """A static constraint made from a function (call, ps) -> bool."""

    def __init__(self, test=None, description=None):
        self._test = test
        self._description = description

    def conforms(self, call, ps):
        return self._test is None or self._test(call, ps)

    def describe(self, call, ps):
        if callable(self._description):
            return self._description(call, ps)
        return self._description


class ConstraintGroup(StaticConstraint):
    """Several constraints under one name. A rule takes the members, see flatten().

    A group of static constraints can also be used as one static constraint.
    """

    def __init__(self, *constraints):
        self.constraints = constraints

    def conforms(self, call, ps):
        return all(c.conforms(call, ps) for c in self.constraints)


def all_of(*constraints):
    """C# And()."""
    return ConstraintGroup(*constraints)


def flatten(constraints):
    """The constraints with groups replaced by their members, and no Nones."""
    for constraint in constraints:
        if isinstance(constraint, ConstraintGroup):
            yield from flatten(constraint.constraints)
        elif constraint is not None:
            yield constraint


def call_suit(suit, call):
    """The given suit, or else the suit of the call. None if there is neither."""
    if suit is not None:
        return suit
    return call.suit if isinstance(call, Bid) else None


def range_text(low, high, limit):
    if low == high:
        return f"{high}"
    if high >= limit:
        return f"{low}+"
    return f"{low}–{high}"
