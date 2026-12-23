"""NoTrump.cs, TwoNoTrump.cs and ThreeNoTrump.cs."""

from dataclasses import dataclass

from bridgit.constraints import (
    BALANCED,
    FLAT,
    IS_FINAL_CALL,
    IS_NOT_FINAL_CALL,
    OPPS_STOPPED,
    Constraint,
    all_of,
    better_or_equal_to,
    better_than,
    dummy_points,
    high_card_points,
    is_last_bid,
    longest_major,
    partner,
    points,
    shape,
)
from bridgit.engine import (
    PositionCalls,
    Role,
    partner_bids,
    partner_choices,
    properties,
    shows,
)
from bridgit.model import PASS, Bid, Strain, Suit

from . import compete, slam, user_text

HEARTS, SPADES = Suit.HEARTS, Suit.SPADES
NT = Strain.NOTRUMP


@dataclass(frozen=True)
class NoTrumpRanges:
    """The point ranges of a 1NT opening, overcall or balancing call."""

    name: str
    # The 1NT bidder.
    open: Constraint
    dont_accept_invite: Constraint
    accept_invite: Constraint
    less_than_super_accept: Constraint
    super_accept: Constraint
    # Partner.
    less_than_invite: Constraint
    invite_game: Constraint
    invite_or_better: Constraint
    game: Constraint
    game_or_better: Constraint
    game_if_super_accept: Constraint
    invite_slam: Constraint
    small_slam: Constraint
    grand_slam: Constraint
    game_as_dummy: Constraint
    invite_as_dummy: Constraint
    small_slam_as_dummy: Constraint
    grand_slam_as_dummy: Constraint


OPENING = NoTrumpRanges(
    name="Open1NT",
    open=all_of(high_card_points(15, 17), points(15, 18)),
    dont_accept_invite=all_of(high_card_points(15, 15), points(15, 16)),
    accept_invite=all_of(high_card_points(16, 17), points(16, 18)),
    less_than_super_accept=all_of(high_card_points(15, 16), points(15, 17)),
    super_accept=all_of(high_card_points(17, 17), points(17, 18)),
    less_than_invite=points(0, 7),
    invite_game=points(8, 9),
    invite_or_better=points(8, 40),
    game=points(10, 15),
    game_or_better=points(10, 40),
    game_if_super_accept=points(6, 15),
    invite_slam=points(16, 17),
    small_slam=points(18, 19),
    grand_slam=points(20, 40),
    invite_as_dummy=dummy_points(8, 9),
    game_as_dummy=dummy_points(10, 16),
    small_slam_as_dummy=dummy_points(17, 20),
    grand_slam_as_dummy=dummy_points(21, 40),
)

OVERCALL = NoTrumpRanges(
    name="Overcall1NT",
    open=all_of(high_card_points(15, 18), points(15, 19)),
    dont_accept_invite=all_of(high_card_points(15, 15), points(15, 16)),
    accept_invite=all_of(high_card_points(16, 18), points(16, 19)),
    less_than_super_accept=all_of(high_card_points(15, 16), points(15, 17)),
    super_accept=all_of(high_card_points(18, 19), points(18, 20)),
    less_than_invite=points(0, 7),
    invite_game=points(8, 9),
    invite_or_better=points(8, 40),
    game=points(10, 15),
    game_or_better=points(10, 40),
    game_if_super_accept=points(6, 15),
    invite_slam=points(16, 17),
    small_slam=points(18, 19),
    grand_slam=points(20, 40),
    invite_as_dummy=dummy_points(8, 9),
    game_as_dummy=dummy_points(10, 16),
    small_slam_as_dummy=dummy_points(17, 20),
    grand_slam_as_dummy=dummy_points(21, 40),
)

# Everything from game upwards can not happen for a passed hand; 40 means never.
BALANCING = NoTrumpRanges(
    name="Balancing1NT",
    open=all_of(high_card_points(13, 15), points(13, 16)),
    dont_accept_invite=all_of(high_card_points(13, 14), points(13, 15)),
    accept_invite=all_of(high_card_points(15, 15), points(15, 16)),
    less_than_super_accept=high_card_points(13, 15),
    super_accept=high_card_points(40, 40),
    less_than_invite=points(0, 10),
    invite_game=points(11, 12),
    invite_or_better=points(11, 40),
    game=points(13, 15),
    game_or_better=points(10, 40),
    game_if_super_accept=points(40, 40),
    invite_slam=points(40, 40),
    small_slam=points(40, 40),
    grand_slam=points(40, 40),
    game_as_dummy=dummy_points(13, 15),
    invite_as_dummy=dummy_points(11, 12),
    small_slam_as_dummy=dummy_points(40, 40),
    grand_slam_as_dummy=dummy_points(40, 40),
)


@dataclass(frozen=True)
class TwoNoTrumpRanges:
    open: Constraint
    respond_no_game: Constraint
    respond_game: Constraint


def _two_notrump_ranges(low, high):
    return TwoNoTrumpRanges(
        open=all_of(high_card_points(low, high), points(low, high + 1)),
        respond_no_game=points(0, max(0, 25 - low - 1)),
        respond_game=points(max(0, 25 - low), 31 - low),
    )


TWO_NT_OPENING = _two_notrump_ranges(20, 21)
TWO_NT_AFTER_2C = _two_notrump_ranges(22, 24)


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
    answers = _conventional_responses(ranges)
    if ps.role is Role.OPENER and ps.role_round == 1:
        return [
            properties(one_nt, partner_bids=answers, announce=user_text.ONE_NOTRUMP_RANGE),
            shows(one_nt, ranges.open, BALANCED),
        ]
    if ps.role is Role.OVERCALLER and ps.role_round == 1:
        if ps.contract.pass_ends_auction and ranges is BALANCING:
            return [
                partner_choices(one_nt, answers),
                shows(one_nt, ranges.open, IS_FINAL_CALL),
            ]
        if ranges is OVERCALL:
            return [
                partner_choices(one_nt, answers),
                shows(one_nt, ranges.open, BALANCED, OPPS_STOPPED, IS_NOT_FINAL_CALL),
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
        partner_choices(two_nt, _respond_to_two_notrump(ranges)),
        shows(two_nt, ranges.open, BALANCED),
    ]


def three_notrump(ranges):
    three_nt = Bid(3, NT)
    return [
        partner_choices(three_nt, _respond_to_three_notrump(ranges)),
        shows(three_nt, ranges.open, BALANCED),
    ]


# ---- Responses to 2NT and 3NT

def _respond_to_two_notrump(ranges):
    def choose(ps):
        from . import stayman, transfers  # They use NoTrumpRanges from here.

        choices = PositionCalls(ps)
        choices.add_rules(stayman.initiate_over_2nt(ranges))
        choices.add_rules(transfers.initiate_over_2nt(ranges))
        choices.add_rules(_natural_over_two_notrump(ranges))
        return choices

    return choose


def _natural_over_two_notrump(ranges):
    no_game, game = ranges.respond_no_game, ranges.respond_game
    three_c, three_d, three_h, three_s = (Bid(3, suit) for suit in Suit)
    return [
        shows(three_c, no_game, shape(5, 11), longest_major(4)),
        shows(three_d, no_game, shape(5, 11), longest_major(4)),
        shows(three_h, no_game, shape(5, 11)),
        shows(three_s, no_game, shape(5, 11)),
        shows(PASS, no_game),
        shows(Bid(3, NT), game, longest_major(4)),
        shows(Bid(4, HEARTS), game, shape(5, 11), better_than(SPADES)),
        shows(Bid(4, SPADES), game, shape(5, 11), better_or_equal_to(HEARTS)),
    ]


def _respond_to_three_notrump(ranges):
    def choose(ps):
        from . import transfers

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


# ---- Responses to 1NT

def _conventional_responses(ranges):
    from . import stayman, transfers  # They use NoTrumpRanges from here.

    def choose(ps):
        if ps.rho.bid is not None and ps.rho.bid != Bid(2, Strain.CLUBS):
            return ps.pair_state.system.get_position_calls(ps)
        choices = PositionCalls(ps)
        choices.add_rules(stayman.initiate(ranges))
        choices.add_rules(transfers.initiate(ranges))
        choices.add_rules(slam.initiate_gerber)
        choices.add_rules(_natural_responses(ranges))
        return choices

    return choose


def _natural_responses(ranges):
    def rules(ps):
        three_h, three_s = Bid(3, HEARTS), Bid(3, SPADES)
        return [
            partner_bids(_opener_rebid(ranges)),
            partner_bids(Bid(4, NT), compete.comp_bids),
            shows(Bid(2, Strain.CLUBS), shape(5, 11), ranges.less_than_invite),
            shows(Bid(2, Strain.DIAMONDS), shape(5, 11), ranges.less_than_invite),
            shows(Bid(2, HEARTS), shape(5, 11), ranges.less_than_invite),
            shows(Bid(2, SPADES), shape(5, 11), ranges.less_than_invite),
            shows(Bid(2, NT), ranges.invite_game, longest_major(4)),
            properties(three_h, forcing_1_round=True),
            properties(three_s, forcing_1_round=True),
            shows(three_h, ranges.game_or_better, shape(5, 11)),
            shows(three_s, ranges.game_or_better, shape(5, 11)),
            shows(Bid(3, NT), ranges.game, longest_major(4)),
            shows(Bid(4, NT), ranges.invite_slam),
            shows(Bid(6, NT), FLAT, ranges.small_slam),
            shows(Bid(6, NT), BALANCED, shape(HEARTS, 2, 3), shape(SPADES, 2, 3),
                  ranges.small_slam),
            shows(PASS, ranges.less_than_invite),
        ]

    return rules


def _opener_rebid(ranges):
    def rules(ps):
        two_nt, three_nt = Bid(2, NT), Bid(3, NT)
        three_h, three_s = Bid(3, HEARTS), Bid(3, SPADES)

        def partner_bid(call):
            return partner(is_last_bid(call))

        return [
            partner_bids(_responder_rebid),
            shows(PASS, partner_bid(three_nt)),
            shows(PASS, ranges.dont_accept_invite, partner_bid(two_nt)),
            shows(PASS, partner_bid(Bid(2, Strain.CLUBS))),
            shows(PASS, partner_bid(Bid(2, Strain.DIAMONDS))),
            shows(PASS, partner_bid(Bid(2, HEARTS))),
            shows(PASS, partner_bid(Bid(2, SPADES))),
            properties(three_h, forcing_1_round=True),
            properties(three_s, forcing_1_round=True),
            shows(three_h, partner_bid(two_nt), ranges.accept_invite, shape(5)),
            shows(three_s, partner_bid(two_nt), ranges.accept_invite, shape(5)),
            shows(three_nt, ranges.accept_invite, partner_bid(two_nt)),
            shows(three_nt, partner_bid(three_h), shape(HEARTS, 0, 2)),
            shows(three_nt, partner_bid(three_s), shape(SPADES, 0, 2)),
            shows(Bid(4, HEARTS), partner_bid(three_h), shape(3, 5)),
            shows(Bid(4, SPADES), partner_bid(three_s), shape(3, 5)),
        ]

    return rules


def _responder_rebid(ps):
    three_nt = Bid(3, NT)
    three_h, three_s = Bid(3, HEARTS), Bid(3, SPADES)
    return [
        shows(three_nt, partner(is_last_bid(three_h)), shape(HEARTS, 0, 2)),
        shows(three_nt, partner(is_last_bid(three_s)), shape(SPADES, 0, 2)),
        shows(Bid(4, HEARTS), partner(is_last_bid(three_h)), shape(3, 4)),
        shows(Bid(4, SPADES), partner(is_last_bid(three_s)), shape(3, 4)),
        shows(PASS),
    ]
