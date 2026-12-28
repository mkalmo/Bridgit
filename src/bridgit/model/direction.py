"""Seats, sides and vulnerability."""

from enum import Enum, IntEnum


class Pair(IntEnum):
    NS = 0
    EW = 1

    def __str__(self):
        return self.name


class Direction(IntEnum):
    N = 0
    E = 1
    S = 2
    W = 3

    def __str__(self):
        return self.name

    @property
    def partner(self):
        return Direction((self + 2) % 4)

    @property
    def lho(self):
        return Direction((self + 1) % 4)

    @property
    def rho(self):
        return Direction((self + 3) % 4)

    @property
    def pair(self):
        return Pair(self % 2)


class Vulnerable(Enum):
    NONE = "None"
    NS = "NS"
    EW = "EW"
    ALL = "All"

    def __str__(self):
        return self.value


class Scoring(Enum):
    MP = "MP"
    IMP = "IMP"

    def __str__(self):
        return self.value
