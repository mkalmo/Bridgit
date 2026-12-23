"""Blackwood.cs and Gerber.cs."""

from bridgit.constraints import (
    CONTRACT_IS_AGREED_STRAIN,
    IS_NON_JUMP,
    SimpleStaticConstraint,
    aces,
    fit,
    key_cards,
    kings,
    pair_aces,
    pair_key_cards,
    pair_kings,
    pair_points,
)
from bridgit.engine import PositionCalls, properties, shows
from bridgit.model import PASS, Bid, Strain, Suit

from . import user_text

NT = Strain.NOTRUMP
CLUBS, DIAMONDS, HEARTS, SPADES = Suit


def _agreed_suit(ps):
    pair = ps.pair_state
    return pair.trump_suit if pair.trump_suit is not None else pair.last_shown_suit


# ---- Blackwood

_BLACKWOOD_SLAM = (32, 100)
_BLACKWOOD_GRAND_SLAM = (36, 100)


def initiate_blackwood(ps):
    suit = _agreed_suit(ps)
    if suit is None:
        return []
    four_nt = Bid(4, NT)
    return [
        properties(four_nt, _respond_key_cards, convention=user_text.BLACKWOOD,
                   forcing_1_round=True),
        shows(four_nt, pair_points(suit, _BLACKWOOD_SLAM)),
    ]


def _required_suit(ps):
    suit = _agreed_suit(ps)
    if suit is None:
        raise RuntimeError("No agreed suit")
    return suit


def _respond_key_cards(ps):
    suit = _required_suit(ps)
    five_c, five_d, five_h, five_s = answers = [Bid(5, s) for s in Suit]
    return PositionCalls(ps).add_rules(
        properties(answers, _place_contract, forcing_1_round=True),
        shows(five_c, key_cards(suit, 1, 4)),
        shows(five_d, key_cards(suit, 0, 3)),
        shows(five_h, key_cards(suit, 2, 5, have_queen=False)),
        shows(five_s, key_cards(suit, 2, 5, have_queen=True)),
    )


def _place_contract(ps):
    suit = _required_suit(ps)
    five_nt = Bid(5, NT)
    return PositionCalls(ps).add_rules(
        properties(five_nt, _respond_kings, forcing_1_round=True),
        shows(five_nt, pair_key_cards(suit, True, 5), pair_points(_BLACKWOOD_GRAND_SLAM)),
        shows(five_nt, pair_key_cards(suit, True, 5), pair_points(_BLACKWOOD_SLAM),
              fit(9, suit)),
        shows(Bid(6, suit), pair_points(_BLACKWOOD_SLAM), pair_key_cards(suit, None, 4, 5)),
        shows(PASS, CONTRACT_IS_AGREED_STRAIN, pair_key_cards(suit, None, 0, 1, 2, 3)),
        shows(Bid(5, suit), pair_key_cards(suit, None, 0, 1, 2, 3)),
        shows(Bid(6, suit), IS_NON_JUMP, pair_key_cards(suit, None, 0, 1, 2, 3)),
    )


def _respond_kings(ps):
    six_c, six_d, six_h, six_s = answers = [Bid(6, s) for s in Suit]
    return PositionCalls(ps).add_rules(
        properties(answers, _try_grand_slam, forcing_1_round=True),
        shows(six_c, kings(0, 4)),
        shows(six_d, kings(1)),
        shows(six_h, kings(2)),
        shows(six_s, kings(3)),
    )


def _try_grand_slam(ps):
    suit = _required_suit(ps)
    return PositionCalls(ps).add_rules(
        shows(Bid(7, suit), pair_key_cards(suit, True, 5), pair_kings(4)),
        shows(PASS, CONTRACT_IS_AGREED_STRAIN),
        shows(Bid(6, suit)),
        # Nowhere else to go.
        shows(Bid(7, suit)),
    )


# ---- Gerber

_GERBER_SLAM = (31, 100)
_GERBER_GRAND_SLAM = (36, 100)


def _partner_bid_low_notrump(call, ps):
    bid = ps.partner.bid
    return bid is not None and bid.strain == NT and bid.level < 3


GERBER_APPLIES = SimpleStaticConstraint(_partner_bid_low_notrump)


def initiate_gerber(ps):
    four_c = Bid(4, CLUBS)
    return [
        properties(four_c, _respond_aces, forcing_1_round=True, convention=user_text.GERBER,
                   only_if=GERBER_APPLIES),
        shows(four_c, GERBER_APPLIES, pair_points(_GERBER_SLAM)),
    ]


def _respond_aces(ps):
    four_d, four_h, four_s, four_nt = answers = [
        Bid(4, DIAMONDS), Bid(4, HEARTS), Bid(4, SPADES), Bid(4, NT)
    ]
    return PositionCalls(ps).add_rules(
        properties(answers, _place_contract_after_aces, forcing_1_round=True),
        shows(four_d, aces(0, 4)),
        shows(four_h, aces(1)),
        shows(four_s, aces(2)),
        shows(four_nt, aces(3)),
    )


def _place_contract_after_aces(ps):
    return PositionCalls(ps).add_rules(
        shows(Bid(7, NT), pair_points(_GERBER_GRAND_SLAM), pair_aces(4)),
        shows(Bid(6, NT), pair_aces(3, 4)),
        shows(Bid(4, NT), pair_aces(0, 1, 2)),
    )
