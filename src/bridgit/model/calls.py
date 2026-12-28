"""Calls. There is exactly one object for each call, so they are never copied."""

from functools import total_ordering

from .cards import Strain
from .errors import FormatError


@total_ordering
class Call:
    """Pass, double, redouble or a bid, ordered as in the auction."""

    __slots__ = ("_value", "_name")

    def __init__(self, value, name):
        self._value = value
        self._name = name

    def __str__(self):
        return self._name

    def __repr__(self):
        return f"<Call {self._name}>"

    def __eq__(self, other):
        if not isinstance(other, Call):
            return NotImplemented
        return self._value == other._value

    def __lt__(self, other):
        if not isinstance(other, Call):
            return NotImplemented
        return self._value < other._value

    def __hash__(self):
        return self._value

    def __reduce__(self):
        return parse_call, (self._name,)


class Bid(Call):
    """Bid(level, strain) returns the shared object for that bid."""

    __slots__ = ("level", "strain")

    def __new__(cls, level, strain):
        if not 1 <= level <= 7:
            raise ValueError(f"Bid level {level} is invalid.  Must be 1 through 7.")
        return _BIDS[level, Strain(strain)]

    def __init__(self, level, strain):
        pass  # Everything is set when the shared objects are built.

    @property
    def suit(self):
        return self.strain.suit

    def jump_over(self, other):
        """How many levels this bid skips compared with the cheapest one."""
        # C# quirk: integer division truncates towards zero, so this is not //.
        return int((self._value - other._value - 1) / 5)


def _build_bid(level, strain):
    bid = object.__new__(Bid)
    Call.__init__(bid, (level - 1) * 5 + strain + 3, f"{level}{strain.letter}")
    bid.level = level
    bid.strain = strain
    return bid


_BIDS = {(level, strain): _build_bid(level, strain) for level in range(1, 8) for strain in Strain}

PASS = Call(0, "Pass")
DOUBLE = Call(1, "X")
REDOUBLE = Call(2, "XX")

_BY_NAME = {str(call): call for call in (PASS, DOUBLE, REDOUBLE, *_BIDS.values())}
_BY_NAME["PASS"] = PASS


def parse_call(text):
    try:
        return _BY_NAME[text]
    except KeyError:
        raise FormatError(f"{text!r} is not a call") from None
