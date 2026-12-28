"""Transfer.cs, transfers over 1NT (Jacoby), 2NT and 3NT.

The ranges are the names in tables/1NT.yaml and 2NT.yaml.
"""

from bridgit.constraints import (
    FIT_8_PLUS,
    OPPS_NOT_STOPPED,
    OPPS_STOPPED,
    better,
    better_or_equal,
    fit,
    is_last_bid,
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
from bridgit.model import PASS, Bid, Strain, Suit

from . import user_text

CLUBS, DIAMONDS, HEARTS, SPADES = Suit
NT = Strain.NOTRUMP

TWO_C, TWO_D, TWO_H, TWO_S = (Bid(2, suit) for suit in Suit)
THREE_C, THREE_D, THREE_H, THREE_S = (Bid(3, suit) for suit in Suit)
_, _, FOUR_H, FOUR_S = (Bid(4, suit) for suit in Suit)
_, _, FIVE_H, FIVE_S = (Bid(5, suit) for suit in Suit)
_, _, SIX_H, SIX_S = (Bid(6, suit) for suit in Suit)
TWO_NT, THREE_NT, FOUR_NT, SIX_NT = (Bid(level, NT) for level in (2, 3, 4, 6))


def _partner_bid(call):
    return partner(is_last_bid(call))


def initiate(ranges):
    def rules(ps):
        weak, invite = ranges["weak"], ranges["invite"]
        strong = ranges["game or better"]
        return [
            convention(None, user_text.JACOBY_TRANSFER),
            properties(TWO_D, forcing_1_round=True, announce=user_text.TRANSFER_TO_HEARTS),
            properties(TWO_H, forcing_1_round=True, announce=user_text.TRANSFER_TO_SPADES),
            properties(TWO_S, forcing_1_round=True, announce=user_text.TRANSFER_TO_CLUBS),
            partner_choices(_accept_transfer(ranges)),
            # Weak hands transfer to the longest major. Invitational 5/5 hands
            # transfer to hearts then bid spades, game-going ones the reverse.
            shows(TWO_D, weak, shape(HEARTS, 5, 11), better(HEARTS, SPADES)),
            shows(TWO_D, invite, shape(HEARTS, 5, 11), shape(SPADES, 0, 5)),
            shows(TWO_D, strong, shape(HEARTS, 5, 11), shape(SPADES, 0, 4)),
            shows(TWO_H, weak, shape(SPADES, 5, 11), better_or_equal(SPADES, HEARTS)),
            shows(TWO_H, invite, shape(SPADES, 5, 11), shape(HEARTS, 0, 4)),
            shows(TWO_H, strong, shape(SPADES, 5, 11)),
            shows(TWO_S, weak, shape(CLUBS, 6, 11)),
            shows(TWO_S, weak, shape(DIAMONDS, 6, 11)),
        ]

    return rules


def _accept_transfer(ranges):
    def choose(ps):
        if ps.rho.bid is not None:
            return ps.pair_state.system.get_position_calls(ps)
        choices = PositionCalls(ps)
        if ps.rho.doubled:
            choices.add_rules(
                partner_bids(PASS, _opener_shows_two(ranges)),
                shows(PASS, _partner_bid(TWO_D), shape(HEARTS, 0, 2)),
                shows(PASS, _partner_bid(TWO_H), shape(SPADES, 0, 2)),
                shows(TWO_H, _partner_bid(TWO_D), shape(3, 5)),
                shows(TWO_S, _partner_bid(TWO_H), shape(3, 5)),
            )
        choices.add_rules(
            partner_bids(_explain_transfer(ranges)),
            shows(THREE_H, _partner_bid(TWO_D), ranges["super accept"], shape(4, 5)),
            shows(THREE_S, _partner_bid(TWO_H), ranges["super accept"], shape(4, 5)),
            shows(TWO_H, _partner_bid(TWO_D)),
            shows(TWO_S, _partner_bid(TWO_H)),
            shows(THREE_C, _partner_bid(TWO_S)),
        )
        return choices

    return choose


def _opener_shows_two(ranges):
    """The opener passed the double, showing two cards. Choose no-trump or the
    seven-card major."""

    def rules(ps):
        suit = HEARTS if ps.last_call == TWO_D else SPADES
        game, invite = ranges["game or better"], ranges["invite"]
        return [
            partner_bids(_opener_rebid(ranges)),
            shows(Bid(4, suit), game, OPPS_NOT_STOPPED),
            shows(Bid(4, suit), shape(6, 10), game),
            shows(THREE_NT, game, OPPS_STOPPED),
            shows(Bid(3, suit), invite, OPPS_NOT_STOPPED),
            shows(Bid(3, suit), shape(6, 10), invite),
            shows(TWO_NT, invite, OPPS_STOPPED),
            shows(Bid(2, suit)),
        ]

    return rules


def _explain_transfer(ranges):
    def rules(ps):
        invite, game = ranges["invite"], ranges["game"]
        return [
            partner_bids(_opener_rebid(ranges)),
            # Invitational 5/5: show the spades.
            shows(TWO_S, invite, shape(5, 11)),
            properties(THREE_H, forcing_1_round=True),
            shows(THREE_H, ranges["game or better"], _partner_bid(TWO_S), shape(5)),
            shows(FOUR_H, ranges["game if super accept"], _partner_bid(THREE_H)),
            shows(FOUR_S, ranges["game if super accept"], _partner_bid(THREE_S)),
            shows(TWO_NT, invite, _partner_bid(TWO_H), shape(HEARTS, 5)),
            shows(TWO_NT, invite, _partner_bid(TWO_S), shape(SPADES, 5)),
            shows(THREE_D, _partner_bid(THREE_C), shape(DIAMONDS, 6, 11)),
            shows(THREE_H, invite, _partner_bid(TWO_H), shape(6, 11)),
            shows(THREE_S, invite, _partner_bid(TWO_S), shape(6, 11)),
            shows(THREE_NT, game, _partner_bid(TWO_H), shape(HEARTS, 5)),
            shows(THREE_NT, game, _partner_bid(TWO_S), shape(SPADES, 5)),
            shows(FOUR_H, game, _partner_bid(TWO_H), shape(6, 11)),
            shows(FOUR_S, game, _partner_bid(TWO_S), shape(6, 11)),
            shows(FOUR_NT, ranges["slam invite"], _partner_bid(TWO_H), shape(HEARTS, 5)),
            shows(FOUR_NT, ranges["slam invite"], _partner_bid(TWO_S), shape(SPADES, 5)),
            shows(PASS, ranges["weak"]),
        ]

    return rules


def _opener_rebid(ranges):
    def rules(ps):
        accept, decline = ranges["maximum"], ranges["minimum"]
        return [
            shows(PASS, is_last_bid(THREE_C), _partner_bid(THREE_D)),
            properties(THREE_H, _place_game_contract, forcing_1_round=True,
                       only_if=is_last_bid(TWO_S)),
            properties(THREE_S, _place_game_contract, forcing_1_round=True,
                       only_if=is_last_bid(TWO_H)),
            # Show a 5-card suit if invited.
            shows(THREE_H, accept, is_last_bid(TWO_S), shape(5), shape(SPADES, 2)),
            shows(THREE_S, accept, is_last_bid(TWO_H), shape(5), shape(HEARTS, 2)),
            shows(THREE_H, decline, is_last_bid(TWO_H), shape(3, 5)),
            shows(THREE_S, decline, is_last_bid(TWO_S), shape(3, 5)),
            shows(FOUR_H, accept, fit()),
            shows(FOUR_H, accept, is_last_bid(TWO_H), _partner_bid(TWO_NT), shape(3, 5)),
            shows(FOUR_H, is_last_bid(TWO_H), _partner_bid(THREE_NT), shape(3, 5)),
            shows(FOUR_H, is_last_bid(TWO_S), _partner_bid(THREE_H), shape(3, 5),
                  better_or_equal(HEARTS, SPADES)),
            shows(FOUR_S, accept, _partner_bid(THREE_S)),
            shows(FOUR_S, accept, is_last_bid(TWO_S), _partner_bid(TWO_NT), shape(3, 5)),
            shows(FOUR_S, is_last_bid(TWO_S), _partner_bid(THREE_NT), shape(3, 5)),
            shows(FOUR_S, is_last_bid(TWO_H), _partner_bid(THREE_S), shape(3, 5),
                  better(SPADES, HEARTS)),
            # No suit to play in, so game in no-trump with the points.
            shows(THREE_NT, accept),
            shows(FIVE_H, _partner_bid(FOUR_NT), fit(), decline),
            shows(FIVE_S, _partner_bid(FOUR_NT), fit(), decline),
            shows(SIX_H, _partner_bid(FOUR_NT), fit(), accept),
            shows(SIX_S, _partner_bid(FOUR_NT), fit(), accept),
            shows(SIX_NT, _partner_bid(FOUR_NT), accept),
            shows(PASS),
        ]

    return rules


def _place_game_contract(ps):
    """Only reached when opener changes suit after an invitation."""
    return PositionCalls(ps).add_rules(
        shows(FOUR_H, FIT_8_PLUS),
        shows(FOUR_S, FIT_8_PLUS),
        shows(THREE_NT),
    )


# ---- Over 2NT

def initiate_over_2nt(ranges):
    accept = _accept_transfer_over_2nt(ranges)
    return [
        properties(THREE_D, accept, forcing_1_round=True, announce=user_text.TRANSFER_TO_HEARTS),
        properties(THREE_H, accept, forcing_1_round=True, announce=user_text.TRANSFER_TO_SPADES),
        # TODO: Invitational 5/5 and so on.
        shows(THREE_D, shape(HEARTS, 5, 11), better(HEARTS, SPADES)),
        shows(THREE_H, shape(SPADES, 5, 11), better_or_equal(SPADES, HEARTS)),
    ]


def _accept_transfer_over_2nt(ranges):
    def choose(ps):
        return PositionCalls(ps).add_rules(
            partner_bids(_explain_transfer_over_2nt(ranges)),
            shows(THREE_H, _partner_bid(THREE_D)),
            shows(THREE_S, _partner_bid(THREE_H)),
        )

    return choose


def _explain_transfer_over_2nt(ranges):
    def rules(ps):
        game = ranges["game"]
        return [
            partner_bids(_place_contract_over_2nt),
            shows(PASS, ranges["weak"]),
            shows(THREE_NT, game, _partner_bid(THREE_H), shape(HEARTS, 5)),
            shows(THREE_NT, game, _partner_bid(THREE_S), shape(SPADES, 5)),
            shows(FOUR_H, game, _partner_bid(THREE_H), shape(6, 11)),
            shows(FOUR_S, game, _partner_bid(THREE_S), shape(6, 11)),
        ]

    return rules


def _place_contract_over_2nt(ps):
    return [shows(FOUR_H, FIT_8_PLUS), shows(FOUR_S, FIT_8_PLUS), shows(PASS)]


# ---- Over 3NT

def initiate_over_3nt(ps):
    four_d = Bid(4, DIAMONDS)
    return [
        properties(four_d, _accept_transfer_over_3nt(HEARTS)),
        partner_choices(FOUR_H, _accept_transfer_over_3nt(SPADES)),
        shows(four_d, shape(HEARTS, 5, 11)),
        shows(FOUR_H, shape(SPADES, 5, 11)),
    ]


def _accept_transfer_over_3nt(suit):
    def choose(ps):
        return PositionCalls(ps).add_rules(shows(Bid(4, suit)))

    return choose
