"""NoTrump.cs, TwoNoTrump.cs and ThreeNoTrump.cs. The answers to 1NT and 2NT are YAML tables."""

from dataclasses import dataclass

from bridgit.constraints import (
    BALANCED,
    IS_FINAL_CALL,
    IS_NOT_FINAL_CALL,
    OPPS_STOPPED,
    Constraint,
    all_of,
    high_card_points,
    points,
    shape,
)
from bridgit.engine import (
    PositionCalls,
    Role,
    partner_choices,
    properties,
    shows,
)
from bridgit.model import PASS, Bid, Strain, Suit

from . import slam, transfers, user_text
from .tables import TABLES

HEARTS, SPADES = Suit.HEARTS, Suit.SPADES
NT = Strain.NOTRUMP

# Names of the point ranges in tables/1NT.yaml and 2NT.yaml.
OPENING = "1NT opening"
OVERCALL = "1NT overcall"
BALANCING = "1NT balancing"
TWO_NT_OPENING = "2NT opening"
TWO_NT_AFTER_2C = "2NT after 2C"


@dataclass(frozen=True)
class ThreeNoTrumpRanges:
    open: Constraint
    respond_no_slam: Constraint


# Only ever bid after 2C.
THREE_NT_AFTER_2C = ThreeNoTrumpRanges(
    open=all_of(high_card_points(25, 27), points(25, 28)),
    respond_no_slam=points(0, 5),
)


# ---- The 1NT call itself

def one_notrump(ps, ranges):
    one_nt = Bid(1, NT)
    answers = respond_to_one_notrump(ranges)
    points_shown = TABLES.words(ranges)["1NT"]
    if ps.role is Role.OPENER and ps.role_round == 1:
        return [
            properties(one_nt, partner_bids=answers, announce=user_text.ONE_NOTRUMP_RANGE),
            shows(one_nt, points_shown, BALANCED),
        ]
    if ps.role is Role.OVERCALLER and ps.role_round == 1:
        if ps.contract.pass_ends_auction and ranges == BALANCING:
            return [
                partner_choices(one_nt, answers),
                shows(one_nt, points_shown, IS_FINAL_CALL),
            ]
        if ranges == OVERCALL:
            return [
                partner_choices(one_nt, answers),
                shows(one_nt, points_shown, BALANCED, OPPS_STOPPED, IS_NOT_FINAL_CALL),
            ]
    return []


def open_notrump(ps):
    return one_notrump(ps, OPENING) + two_notrump(TWO_NT_OPENING)


def strong_overcall(ps):
    return one_notrump(ps, OVERCALL)


def balancing_overcall(ps):
    return one_notrump(ps, BALANCING)


def two_notrump(ranges):
    two_nt = Bid(2, NT)
    return [
        partner_choices(two_nt, TABLES.answers("2NT", ranges)),
        shows(two_nt, TABLES.words(ranges)["2NT"], BALANCED),
    ]


def three_notrump(ranges):
    three_nt = Bid(3, NT)
    return [
        partner_choices(three_nt, _respond_to_three_notrump(ranges)),
        shows(three_nt, ranges.open, BALANCED),
    ]


# ---- Responses

def _respond_to_three_notrump(ranges):
    def choose(ps):
        choices = PositionCalls(ps)
        choices.add_rules(slam.initiate_gerber)
        choices.add_rules(transfers.initiate_over_3nt)
        four_h, four_s = Bid(4, HEARTS), Bid(4, SPADES)
        choices.add_rules([
            shows(four_h, ranges.respond_no_slam, shape(5, 11)),
            shows(four_s, ranges.respond_no_slam, shape(5, 11)),
            shows(PASS, ranges.respond_no_slam),
        ])
        return choices

    return choose


def respond_to_one_notrump(ranges):
    answers = TABLES.answers("1NT", ranges)

    def choose(ps):
        # Over 2C a double is Stayman.
        if ps.rho.bid is not None and ps.rho.bid != Bid(2, Strain.CLUBS):
            return ps.pair_state.system.get_position_calls(ps)
        return answers(ps)

    return choose
