"""Static constraints: what has happened in the auction."""

from bridgit.model import Bid

from .base import ConstraintGroup, SimpleStaticConstraint, StaticConstraint, call_suit

__all__ = [
    "BOTH_NOT_VUL",
    "CONTRACT_IS_AGREED_STRAIN",
    "IS_CUE_BID",
    "IS_FAV_VUL",
    "IS_FINAL_CALL",
    "IS_FORCED_TO_BID",
    "IS_FORCED_TO_GAME",
    "IS_JUMP_SHIFT",
    "IS_NEW_SUIT",
    "IS_NON_JUMP",
    "IS_NOT_CUE_BID",
    "IS_NOT_FINAL_CALL",
    "IS_NOT_REBID",
    "IS_NOT_REVERSE",
    "IS_NOT_VUL",
    "IS_OPPS_CONTRACT",
    "IS_PARTNERS_SUIT",
    "IS_REBID",
    "IS_REVERSE_BID",
    "IS_SINGLE_JUMP",
    "IS_VUL",
    "BidHistory",
    "IsCueBid",
    "HasShownSuit",
    "JumpBid",
    "NewSuit",
    "PositionProxy",
    "has_shown_suit",
    "is_bid_available",
    "is_jump",
    "is_last_bid",
    "is_opening_bid",
    "is_seat",
    "not_",
    "partner",
    "rho",
]


class BidHistory(StaticConstraint):
    """With `previous`, that was this seat's call. Without, same suit as it."""

    def __init__(self, level, previous=None):
        self._level = level
        self._previous = previous

    def conforms(self, call, ps):
        previous = ps.get_bid_history(self._level)
        if previous is None:
            return False
        if self._previous is not None:
            return previous == self._previous
        if isinstance(call, Bid) and isinstance(previous, Bid):
            return call.suit == previous.suit
        return False


class IsCueBid(StaticConstraint):
    """A suit the opponents have shown."""

    def __init__(self, suit=None):
        self._suit = suit

    def conforms(self, call, ps):
        suit = call_suit(self._suit, call)
        return suit is not None and ps.opps_pair_state.have_shown_suit(suit)


class NewSuit(StaticConstraint):
    """A suit this side has not shown."""

    def __init__(self, suit=None):
        self._suit = suit

    def conforms(self, call, ps):
        suit = call_suit(self._suit, call)
        return suit is not None and ps.pair_state.first_to_show(suit) is None

    def describe(self, call, ps):
        return "new suit"


class HasShownSuit(StaticConstraint):
    def __init__(self, suit=None, either_partner=False):
        self._suit = suit
        self._either_partner = either_partner

    def conforms(self, call, ps):
        suit = call_suit(self._suit, call)
        if suit is None:
            return False
        first = ps.pair_state.first_to_show(suit)
        return first is not None and (self._either_partner or first is ps)


class JumpBid(StaticConstraint):
    def __init__(self, *levels):
        self._levels = levels

    def conforms(self, call, ps):
        return isinstance(call, Bid) and ps.contract.is_jump(call) in self._levels


class PositionProxy(StaticConstraint):
    """Applies a static constraint to another seat."""

    def __init__(self, seat, constraint):
        self._seat = seat  # "partner", "lho" or "rho"
        self._constraint = constraint

    def conforms(self, call, ps):
        return self._constraint.conforms(call, getattr(ps, self._seat))

    def describe(self, call, ps):
        describe = getattr(self._constraint, "describe", None)
        if describe is None:
            return None
        name = "partner" if self._seat == "partner" else self._seat.upper()
        return f"{name} {describe(call, getattr(ps, self._seat)) or ''}"


def not_(constraint):
    def description(call, ps):
        describe = getattr(constraint, "describe", None)
        text = describe(call, ps) if describe else None
        return f"not {text}" if text else None

    return SimpleStaticConstraint(lambda call, ps: not constraint.conforms(call, ps), description)


def partner(constraint):
    return PositionProxy("partner", constraint)


def rho(constraint):
    return PositionProxy("rho", constraint)


def is_seat(*seats):
    return SimpleStaticConstraint(
        lambda call, ps: ps.seat in seats, f"seat {','.join(map(str, seats))}"
    )


def is_last_bid(call):
    return BidHistory(0, call)


def is_opening_bid(bid):
    return SimpleStaticConstraint(lambda call, ps: ps.opening_bid == bid)


def is_jump(*levels):
    return JumpBid(*levels)


def is_bid_available(level, suit):
    return SimpleStaticConstraint(lambda call, ps: ps.is_valid_next_call(Bid(level, suit)))


def has_shown_suit(suit=None, either_partner=False):
    return HasShownSuit(suit, either_partner)


def _contract_is_agreed_strain(call, ps):
    bid = ps.contract.bid
    # With a no-trump contract and no suit shown this is true: both are None.
    return (
        bid is not None
        and ps.contract.is_ours(ps.direction)
        and bid.suit == ps.pair_state.last_shown_suit
    )


IS_CUE_BID = IsCueBid()
IS_NOT_CUE_BID = not_(IS_CUE_BID)
IS_REBID = BidHistory(0)
IS_NOT_REBID = not_(IS_REBID)
IS_NEW_SUIT = ConstraintGroup(IS_NOT_CUE_BID, NewSuit())

IS_NON_JUMP = is_jump(0)
IS_SINGLE_JUMP = is_jump(1)
IS_JUMP_SHIFT = ConstraintGroup(IS_SINGLE_JUMP, IS_NEW_SUIT)
IS_PARTNERS_SUIT = partner(has_shown_suit())

IS_VUL = SimpleStaticConstraint(lambda call, ps: ps.is_vulnerable, "vul")
IS_NOT_VUL = SimpleStaticConstraint(lambda call, ps: not ps.is_vulnerable, "not vul")
IS_FAV_VUL = SimpleStaticConstraint(
    lambda call, ps: not ps.is_vulnerable and ps.rho.is_vulnerable, "favorable vul"
)
BOTH_NOT_VUL = SimpleStaticConstraint(
    lambda call, ps: not ps.is_vulnerable and not ps.rho.is_vulnerable, "none vul"
)

IS_REVERSE_BID = SimpleStaticConstraint(lambda call, ps: ps.is_reverse(call), "reverse")
IS_NOT_REVERSE = not_(IS_REVERSE_BID)
IS_FORCED_TO_BID = SimpleStaticConstraint(lambda call, ps: ps.forced_to_bid)
IS_FORCED_TO_GAME = SimpleStaticConstraint(lambda call, ps: ps.pair_state.forced_to_game)
IS_FINAL_CALL = SimpleStaticConstraint(
    lambda call, ps: ps.contract.pass_ends_auction, "pass ends auction"
)
IS_NOT_FINAL_CALL = not_(IS_FINAL_CALL)
IS_OPPS_CONTRACT = SimpleStaticConstraint(
    lambda call, ps: ps.is_opponents_contract, "opps contract"
)
CONTRACT_IS_AGREED_STRAIN = SimpleStaticConstraint(_contract_is_agreed_strain)
