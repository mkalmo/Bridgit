"""Open.cs."""

from bridgit.constraints import (
    BALANCED,
    BOTH_NOT_VUL,
    DECENT_PLUS_SUIT,
    EXCELLENT_PLUS_SUIT,
    GOOD_PLUS_SUIT,
    IS_FAV_VUL,
    IS_NOT_VUL,
    IS_VUL,
    LONGEST_SUIT,
    NOT_BALANCED,
    PASS_IN_4TH_SEAT,
    all_of,
    bad_suit,
    better_or_equal_to,
    better_than,
    is_seat,
    longer,
    longer_or_equal_to,
    longer_than,
    longest_major,
    points,
    shape,
)
from bridgit.engine import PositionCalls, partner_bids, shows
from bridgit.model import PASS, SUITS, Bid, Strain, Suit

from . import notrump, solid_suit, strong_two_club
from .pending import not_ported

_C, _D, _H, _S = (Bid(1, suit) for suit in SUITS)
CLUBS, DIAMONDS, HEARTS, SPADES = SUITS

ONE_LEVEL = points(12, 21)
MINIMUM = points(12, 16)
MEDIUM_OR_BETTER = points(17, 21)
DONT_OPEN = points(0, 11)


def position_calls(ps):
    choices = PositionCalls(ps)
    choices.add_rules(solid_suit.bids)
    choices.add_rules(strong_two_club.open_2c)
    choices.add_rules(notrump.open_notrump)
    choices.add_rules(_open_suit_weak)
    choices.add_rules(_open_suit)
    if ps.seat != 4:
        choices.add_pass_rule(DONT_OPEN)
    return choices


def _open_suit(ps):
    rules = [
        partner_bids(_C, not_ported("Respond.OneClub")),
        partner_bids(_D, not_ported("Respond.OneDiamond")),
        partner_bids(_H, not_ported("Respond.OneHeart")),
        partner_bids(_S, not_ported("Respond.OneSpade")),
        # In 4th seat we want to pass if the Rule of 15 does not apply.
        shows(PASS, is_seat(4), PASS_IN_4TH_SEAT),
    ]
    # In 3rd seat good 4-card majors with a minimum hand come first.
    if ps.seat == 3:
        rules += _third_seat_four_card_major(all_of(IS_VUL, NOT_BALANCED, points(11, 13)))
        rules += _third_seat_four_card_major(all_of(IS_NOT_VUL, BALANCED, points(11, 13)))
        rules += _third_seat_four_card_major(all_of(IS_NOT_VUL, NOT_BALANCED, points(10, 13)))
    rules += [
        # With medium hands or better always bid the longest suit first.
        shows(_C, MEDIUM_OR_BETTER, shape(4, 10), LONGEST_SUIT),
        shows(_D, MEDIUM_OR_BETTER, shape(4, 10), LONGEST_SUIT),
        # 5/4 or 6/5 clubs and diamonds with a minimum: diamonds, to avoid a reverse.
        shows(_D, MINIMUM, shape(CLUBS, 5), shape(DIAMONDS, 4)),
        shows(_D, MINIMUM, shape(CLUBS, 6), shape(DIAMONDS, 5)),
        shows(_C, ONE_LEVEL, LONGEST_SUIT, shape(HEARTS, 0, 4)),
        shows(_C, ONE_LEVEL, shape(3), shape(DIAMONDS, 0, 3), longest_major(4)),
        shows(_C, ONE_LEVEL, shape(4, 11), longer_than(DIAMONDS), longest_major(4)),
        shows(_D, ONE_LEVEL, LONGEST_SUIT, shape(HEARTS, 0, 4)),
        shows(_D, ONE_LEVEL, shape(3), shape(CLUBS, 0, 2), longest_major(4)),
        shows(_D, ONE_LEVEL, shape(4, 10), longer_or_equal_to(CLUBS), longest_major(4)),
        # Longer hearts than spades but too weak to reverse: spades first.
        shows(_S, MINIMUM, shape(5, 10), longer(HEARTS, SPADES)),
        shows(_H, ONE_LEVEL, shape(5, 10), longer_than(SPADES)),
        shows(_S, ONE_LEVEL, shape(5, 10), longer_or_equal_to(HEARTS)),
    ]
    # Weak openings in 3rd seat. The 4-card majors have had priority already.
    if ps.seat == 3:
        rules += _third_seat_weak(all_of(IS_VUL, NOT_BALANCED, points(11, 11)))
        rules += _third_seat_weak(all_of(IS_NOT_VUL, BALANCED, DECENT_PLUS_SUIT, points(11, 11)))
        rules += _third_seat_weak(all_of(IS_NOT_VUL, NOT_BALANCED, points(10, 11)))
    # The list has a pass rule for 4th seat, so it also needs the plain one.
    rules.append(shows(PASS, is_seat(4), DONT_OPEN))
    return rules


def _third_seat_four_card_major(range_):
    return [
        shows(_S, range_, GOOD_PLUS_SUIT, shape(4), better_or_equal_to(HEARTS)),
        shows(_H, range_, GOOD_PLUS_SUIT, shape(4), better_than(SPADES)),
    ]


def _third_seat_weak(range_):
    return [
        # A 3-card suit is never opened weak.
        shows(_C, range_, LONGEST_SUIT, shape(HEARTS, 0, 4)),
        shows(_C, range_, shape(4, 11), longer_than(DIAMONDS), longest_major(4)),
        shows(_D, range_, LONGEST_SUIT, shape(HEARTS, 0, 4)),
        shows(_D, range_, shape(4, 10), longer_or_equal_to(CLUBS), longest_major(4)),
        shows(_H, range_, shape(5, 10), longer_than(SPADES)),
        shows(_S, range_, shape(5, 10), longer_or_equal_to(HEARTS)),
    ]


def _open_suit_weak(ps):
    rules = [partner_bids(not_ported("Respond.WeakOpen"))]
    three_clubs = Bid(3, Strain.CLUBS)

    def weak(*constraints, only_level=None):
        _add_weak_rules(rules, all_of(*constraints), only_level)

    def weak_3c(*constraints):
        _add_weak_bid(rules, three_clubs, all_of(*constraints))

    if ps.seat == 1:
        weak(IS_FAV_VUL, points(4, 11))
        weak(IS_FAV_VUL, points(8, 11), shape(5), EXCELLENT_PLUS_SUIT, only_level=2)
        weak(BOTH_NOT_VUL, points(5, 11), DECENT_PLUS_SUIT)
        weak(IS_VUL, points(7, 11), GOOD_PLUS_SUIT)
        weak_3c(IS_NOT_VUL, shape(6), points(5, 11), GOOD_PLUS_SUIT)
        weak_3c(IS_VUL, shape(6), points(7, 11), GOOD_PLUS_SUIT)
    elif ps.seat == 2:
        weak(IS_NOT_VUL, points(6, 11), DECENT_PLUS_SUIT)
        weak(IS_VUL, points(8, 11), GOOD_PLUS_SUIT)
        weak_3c(IS_NOT_VUL, shape(6), points(6, 11), GOOD_PLUS_SUIT)
        weak_3c(IS_VUL, shape(6), points(8, 11), EXCELLENT_PLUS_SUIT)
    elif ps.seat == 3:
        weak(IS_FAV_VUL, points(2, 13))
        weak(IS_FAV_VUL, points(2, 13), shape(5), GOOD_PLUS_SUIT, only_level=2)
        weak(BOTH_NOT_VUL, points(4, 13), DECENT_PLUS_SUIT)
        weak(BOTH_NOT_VUL, points(4, 13), shape(5), EXCELLENT_PLUS_SUIT, only_level=2)
        weak(IS_VUL, points(6, 13), GOOD_PLUS_SUIT)
        weak_3c(IS_FAV_VUL, shape(6), points(2, 13))
        weak_3c(BOTH_NOT_VUL, shape(6), points(4, 13), DECENT_PLUS_SUIT)
        weak_3c(IS_VUL, shape(6), points(6, 13), GOOD_PLUS_SUIT)
    else:
        weak(points(10, 15), DECENT_PLUS_SUIT)
        weak_3c(shape(6), points(10, 15), EXCELLENT_PLUS_SUIT)
    return rules


def _add_weak_rules(rules, constraint, only_level):
    """6-card suits at level 2, 7 at level 3 and 8 at level 4. With only_level the
    constraint itself says how long the suit is."""
    for level in (2, 3, 4) if only_level is None else (only_level,):
        at_level = constraint
        if only_level is None:
            at_level = all_of(constraint, shape(level + 4))
        for suit in SUITS:
            bid = Bid(level, suit)
            if bid != Bid(2, Strain.CLUBS):
                _add_weak_bid(rules, bid, at_level)


def _add_weak_bid(rules, bid, constraint):
    if bid.suit not in (Suit.HEARTS, Suit.SPADES):
        rules.append(shows(bid, constraint, shape(HEARTS, 0, 3), shape(SPADES, 0, 3)))
    if bid.suit == Suit.HEARTS:
        rules.append(shows(bid, constraint, shape(SPADES, 0, 3)))
    else:
        rules.append(shows(bid, constraint, shape(HEARTS, 4, 5), bad_suit(HEARTS)))
    if bid.suit == Suit.SPADES:
        rules.append(shows(bid, constraint, shape(HEARTS, 0, 3)))
    else:
        rules.append(shows(bid, constraint, shape(SPADES, 4, 5), bad_suit(SPADES)))
