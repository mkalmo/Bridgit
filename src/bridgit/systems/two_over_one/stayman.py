"""Stayman.cs, over 1NT and 2NT."""

from bridgit.constraints import (
    FIT_8_PLUS,
    NOT_FLAT,
    fit,
    is_last_bid,
    longer_or_equal_to,
    longer_than,
    pair_points,
    partner,
    shape,
)
from bridgit.engine import (
    PositionCalls,
    convention,
    partner_bids,
    partner_choices,
    properties,
    shows,
)
from bridgit.model import DOUBLE, PASS, Bid, Strain, Suit

from . import slam, user_text

CLUBS, DIAMONDS, HEARTS, SPADES = Suit
NT = Strain.NOTRUMP


def initiate(ranges):
    def rules(ps):
        call = Bid(2, CLUBS)
        if ps.rho.bid is not None:
            if ps.rho.bid != call:
                raise RuntimeError("Stayman over interference other than 2C")
            call = DOUBLE  # Stolen bid.
        invite = ranges.invite_or_better
        return [
            convention(call, user_text.STAYMAN),
            properties(call, _answer(ranges), forcing_1_round=True),
            shows(call, invite, shape(HEARTS, 4), shape(SPADES, 0, 4), NOT_FLAT),
            shows(call, invite, shape(SPADES, 4), shape(HEARTS, 0, 4), NOT_FLAT),
            shows(call, invite, shape(HEARTS, 4), shape(SPADES, 5)),
            shows(call, invite, shape(HEARTS, 5), shape(SPADES, 4)),
            shows(call, ranges.less_than_invite, shape(DIAMONDS, 4, 5), shape(HEARTS, 4),
                  shape(SPADES, 4)),
        ]

    return rules


def _answer(ranges):
    def choose(ps):
        return PositionCalls(ps).add_rules(
            partner_choices(Bid(2, DIAMONDS), _respond_to_2d(ranges)),
            partner_choices(Bid(2, HEARTS), _respond_to_major(ranges, HEARTS)),
            partner_choices(Bid(2, SPADES), _respond_to_major(ranges, SPADES)),
            shows(Bid(2, DIAMONDS), shape(HEARTS, 0, 3), shape(SPADES, 0, 3)),
            shows(Bid(2, HEARTS), shape(4, 5), longer_or_equal_to(SPADES)),
            shows(Bid(2, SPADES), shape(4, 5), longer_than(HEARTS)),
        )

    return choose


def _respond_to_2d(ranges):
    def choose(ps):
        two_nt, three_nt = Bid(2, NT), Bid(3, NT)
        two_h, two_s = Bid(2, HEARTS), Bid(2, SPADES)
        three_h, three_s = Bid(3, HEARTS), Bid(3, SPADES)
        choices = PositionCalls(ps)
        choices.add_rules(
            shows(PASS, ranges.less_than_invite),
            properties(three_h, _game_new_major(HEARTS), forcing_1_round=True),
            properties(three_s, _game_new_major(SPADES), forcing_1_round=True),
            # With a 5-card major and game values, show it.
            shows(three_s, ranges.game_or_better, shape(5)),
            shows(three_h, ranges.game_or_better, shape(5)),
            # Invitational 5/4.
            partner_choices(two_h, _place_contract_new_major(ranges, HEARTS)),
            partner_choices(two_s, _place_contract_new_major(ranges, SPADES)),
            shows(two_h, ranges.invite_game, shape(5)),
            shows(two_s, ranges.invite_game, shape(5)),
            properties(two_nt, _place_contract_2nt_invite(ranges)),
            shows(two_nt, ranges.invite_game),
            shows(three_nt, ranges.game),
            shows(Bid(4, NT), pair_points((30, 31))),
        )
        choices.add_rules(gerber_after_2d)
        return choices

    return choose


def gerber_after_2d(ps):
    """Differs from C#, whose Gerber needs a no-trump bid by partner, so that a strong hand
    passes 2D. tools/csharp_rules.py has the C# version."""
    four_c = Bid(4, CLUBS)
    return [
        properties(four_c, slam.respond_aces, forcing_1_round=True, convention=user_text.GERBER),
        shows(four_c, pair_points((32, 100))),
    ]


def _respond_to_major(ranges, major):
    def choose(ps):
        two_nt, three_nt = Bid(2, NT), Bid(3, NT)
        return PositionCalls(ps).add_rules(
            shows(PASS, ranges.less_than_invite),
            shows(Bid(7, major), shape(4, 5), ranges.grand_slam_as_dummy),
            shows(Bid(6, major), shape(4, 5), ranges.small_slam_as_dummy),
            shows(Bid(4, major), shape(4, 5), ranges.game_as_dummy),
            properties(Bid(3, major), _place_contract_major_invite(ranges, major)),
            shows(Bid(3, major), shape(4, 5), ranges.invite_as_dummy),
            partner_choices(three_nt, _check_opener_spade_game),
            shows(three_nt, ranges.game, shape(major, 0, 3)),
            partner_choices(two_nt, _place_contract_2nt_invite(ranges)),
            shows(two_nt, ranges.invite_game, shape(major, 0, 3)),
        )

    return choose


def _check_opener_spade_game(ps):
    return PositionCalls(ps).add_rules(shows(Bid(4, SPADES), FIT_8_PLUS), shows(PASS))


def _game_new_major(major):
    def choose(ps):
        return PositionCalls(ps).add_rules(shows(Bid(4, major), FIT_8_PLUS), shows(Bid(3, NT)))

    return choose


def _place_contract_new_major(ranges, major):
    def choose(ps):
        return PositionCalls(ps).add_rules(
            shows(PASS, ranges.dont_accept_invite, fit(major)),
            shows(Bid(2, NT), ranges.dont_accept_invite),
            shows(Bid(4, major), FIT_8_PLUS, ranges.accept_invite),
            shows(Bid(3, NT), ranges.accept_invite),
        )

    return choose


def _place_contract_2nt_invite(ranges):
    def choose(ps):
        three_s = Bid(3, SPADES)
        return PositionCalls(ps).add_rules(
            properties(three_s, _check_spade_game(ranges)),
            shows(three_s, ranges.dont_accept_invite, FIT_8_PLUS),
            shows(Bid(4, SPADES), ranges.accept_invite, FIT_8_PLUS),
            shows(Bid(3, NT), ranges.accept_invite),
            shows(PASS, ranges.dont_accept_invite),
        )

    return choose


def _place_contract_major_invite(ranges, major):
    def choose(ps):
        return PositionCalls(ps).add_rules(
            shows(Bid(4, major), ranges.accept_invite, FIT_8_PLUS),
            shows(PASS, ranges.dont_accept_invite),
        )

    return choose


def _check_spade_game(ranges):
    def choose(ps):
        return PositionCalls(ps).add_rules(
            shows(Bid(4, SPADES), ranges.game_as_dummy, shape(4, 5)),
            shows(PASS),
        )

    return choose


# ---- Over 2NT

def initiate_over_2nt(ranges):
    def rules(ps):
        call = Bid(3, CLUBS)
        if ps.rho.get_bid_history(0) == call:
            call = DOUBLE  # Stolen bid.
        game = ranges.respond_game
        return [
            properties(call, _answer_over_2nt, forcing_1_round=True),
            shows(call, game, shape(HEARTS, 4), NOT_FLAT),
            shows(call, game, shape(SPADES, 4), NOT_FLAT),
            shows(call, game, shape(HEARTS, 4), shape(SPADES, 5)),
            shows(call, game, shape(HEARTS, 5), shape(SPADES, 4)),
        ]

    return rules


def _answer_over_2nt(ps):
    return PositionCalls(ps).add_rules(
        partner_bids(_responder_rebid_over_2nt),
        shows(Bid(3, DIAMONDS), shape(HEARTS, 0, 3), shape(SPADES, 0, 3)),
        # With 4-4 hearts come first.
        shows(Bid(3, HEARTS), shape(4, 5), longer_or_equal_to(SPADES)),
        shows(Bid(3, SPADES), shape(4, 5), longer_than(HEARTS)),
    )


def _responder_rebid_over_2nt(ps):
    three_h, three_s = Bid(3, HEARTS), Bid(3, SPADES)
    after_3d = partner(is_last_bid(Bid(3, DIAMONDS)))
    return [
        properties([three_h, three_s], _opener_rebid_over_2nt, forcing_1_round=True),
        shows(three_h, shape(5), after_3d),
        shows(three_s, shape(5), after_3d),
        shows(Bid(4, HEARTS), FIT_8_PLUS),
        shows(Bid(4, SPADES), FIT_8_PLUS),
        shows(Bid(3, NT)),
    ]


def _opener_rebid_over_2nt(ps):
    return PositionCalls(ps).add_rules(
        shows(Bid(4, HEARTS), FIT_8_PLUS),
        shows(Bid(4, SPADES), FIT_8_PLUS),
        shows(Bid(3, NT), fit(HEARTS, False), fit(SPADES, False)),
    )
