"""Responder's first call after partner opened and the next hand bid something.

A double leaves the system as it was, except that over 1C a redouble shows what a double shows
over an overcall.
"""

from functools import partial

from bridgit.constraints import (
    IS_NON_JUMP,
    NOT_BALANCED,
    OPPS_STOPPED,
    high_card_points,
    shape,
)
from bridgit.engine import partner_bids, shows
from bridgit.model import DOUBLE, PASS, SUITS, Bid, Strain

from .compete import answer_double, cheapest, contested, takeout_applies, unbid_suits
from .fallback import MAJORS, slams
from .game_force import game_force, notrump
from .partnership import accepts, forcing, to_play

CLUBS, DIAMONDS, HEARTS, SPADES = SUITS
NT = Strain.NOTRUMP

ANY_GAME = high_card_points(13, 40)


def first_bid(ps):
    opening = ps.partner.bid
    if opening == Bid(1, NT):
        return _over_1nt(ps)
    if opening == Bid(1, CLUBS):
        return _over_strong_club(ps)
    if opening.level == 1 or opening == Bid(2, CLUBS):
        return _over_limited(ps, opening)
    return contested(ps)


def _natural(ps):
    """The suit of their bid if they have it, or None if the bid is artificial or no-trump."""
    suit = ps.contract.bid.suit
    return suit if suit is not None and ps.opps_pair_state.have_shown_suit(suit) else None


def _by_length(suits, shortest):
    """Pairs of a length and a suit: the longest first, and the higher of two."""
    return [(n, suit) for n in range(13, shortest - 1, -1) for suit in sorted(suits)[::-1]]


# 1NT.


def _over_1nt(ps):
    bid, theirs = ps.contract.bid, _natural(ps)
    game = high_card_points(10, 40)
    three_notrump = Bid(3, NT)
    suits = [suit for suit in SUITS if not ps.opps_pair_state.have_shown_suit(suit)]
    rules = [*slams(ps), *to_play(DOUBLE, three_notrump, *(Bid(2, suit) for suit in SUITS))]
    for major in (HEARTS, SPADES):
        if major in suits:
            three, four = Bid(3, major), Bid(4, major)
            rules += [
                *to_play(four),
                forcing(three, lambda ps, four=four: [
                    shows(four, shape(3, 13)), shows(three_notrump),
                ], to_game=True),
                shows(four, game, shape(6, 13)),
                shows(three, game, shape(5, 13)),
            ]
    if theirs is not None:
        rules.append(shows(DOUBLE, high_card_points(8, 40), shape(theirs, 4, 13)))
    rules.append(shows(three_notrump, game, OPPS_STOPPED))
    if bid.level == 2:
        rules += [
            shows(Bid(2, suit), high_card_points(0, 9), shape(n))
            for n, suit in _by_length(suits, 5)
        ]
    if bid.level == 2 and theirs not in (None, CLUBS):
        return [*rules, *_natural_over_two(theirs, suits, game), shows(PASS)]
    return [*rules, shows(DOUBLE, high_card_points(8, 40)), shows(PASS)]


def _natural_over_two(theirs, suits, game):
    """Over 2D, 2H or 2S: a six-card minor to play, 2NT to invite, and their suit to ask for a
    stopper."""
    cue, two_notrump = Bid(3, theirs), Bid(2, NT)
    rules = [
        forcing(cue, game_force, to_game=True, convention="Stopper ask"),
        shows(cue, game),
        partner_bids(two_notrump, accepts(Bid(3, NT), 16)),
        shows(two_notrump, high_card_points(8, 9), OPPS_STOPPED),
    ]
    for n, suit in _by_length([suit for suit in suits if not suit.is_major], 6):
        rules += [*to_play(Bid(3, suit)), shows(Bid(3, suit), high_card_points(0, 9), shape(n))]
    return rules


# 1C.


def _over_strong_club(ps):
    """With 8+ points a five-card suit, no-trump with a stopper, or else their suit, all forcing
    to game. A double is 5-7 points."""
    good = high_card_points(8, 40)
    three_notrump = Bid(3, NT)
    rules = []
    suits = [suit for suit in SUITS if not ps.opps_pair_state.have_shown_suit(suit)]
    for n, suit in _by_length(suits, 5):
        bid = cheapest(ps, suit)
        if bid < three_notrump:
            rules += [forcing(bid, game_force, to_game=True), shows(bid, good, shape(n))]
        elif suit.is_major and bid.level == 4 and n >= 6:
            rules += [*to_play(bid), shows(bid, good, shape(n))]
    lowest = cheapest(ps, NT)
    if lowest.level <= 3:
        if lowest.level < 3:
            rules.append(forcing(lowest, game_force, to_game=True))
        rules.append(shows(lowest, good, OPPS_STOPPED))
    if ps.contract.bid < three_notrump:
        shown = ps.opps_pair_state.shown_suits
        cue = cheapest(ps, shown[-1]) if shown else None
        if cue is not None and cue < three_notrump:
            rules += [forcing(cue, _stopper_answers, to_game=True, convention="Stopper ask"),
                      shows(cue, good)]
        else:
            # No room for their suit, so there may be no stopper.
            rules.append(shows(three_notrump, good))
        rules += values(DOUBLE)
    else:
        rules += [*to_play(DOUBLE), shows(DOUBLE, good)]
    return [*rules, shows(PASS, high_card_points(0, 7))]


def values(call):
    """5-7 points: a double of an overcall over 1C, and a redouble if they doubled 1C."""
    return [forcing(call, _after_values), shows(call, high_card_points(5, 7))]


def _stopper_answers(ps):
    """Opener bids no-trump with a stopper. Six cards in a major come first."""
    rules = [partner_bids(game_force)]
    for major in MAJORS:
        bid = cheapest(ps, major)
        if not ps.opps_pair_state.have_shown_suit(major) and bid <= Bid(4, major):
            if bid.level < 4:
                rules.append(forcing(bid, game_force, to_game=True))
            rules.append(shows(bid, shape(6, 13)))
    two = Bid(2, NT)
    if ps.is_valid_next_call(two):
        rules.append(forcing(two, game_force, to_game=True))
    rules += [shows(rule.call, *rule.constraints, OPPS_STOPPED) for rule in notrump(ps)]
    return [*rules, *game_force(ps)]


def _after_values(ps):
    """Opener after responder's double or redouble. Responder has 5-7 points, so
    20 are enough for game. A suit is at least five cards, and forcing at the one level."""
    theirs, game = _natural(ps), high_card_points(20, 40)
    three_notrump = Bid(3, NT)
    rules = [partner_bids(contested), *slams(ps)]
    if theirs is not None and ps.is_opponents_contract:
        rules.append(shows(PASS, shape(theirs, 5, 13)))
    suits = [suit for suit in SUITS if not ps.opps_pair_state.have_shown_suit(suit)]
    for n, suit in _by_length(suits, 5):
        bid = cheapest(ps, suit)
        jump = Bid(bid.level + 1, suit)
        if jump < three_notrump:
            rules += [
                forcing(jump, game_force, to_game=True),
                shows(jump, game, shape(n)),
            ]
        elif suit.is_major:
            rules.append(shows(Bid(4, suit), game, shape(n)))
        if bid.level == 1:
            rules.append(forcing(bid, partial(_over_one_of_a_suit, suit)))
        rules.append(shows(bid, shape(n)))
    lowest = cheapest(ps, NT)
    if lowest < three_notrump:
        rules.append(shows(three_notrump, game, OPPS_STOPPED))
    return [*rules, shows(lowest)]


def _over_one_of_a_suit(suit, ps):
    """Responder has 5-7 points and opener 17-19 with five cards, so a maximum with a fit for a
    major is enough for game."""
    rules = [partner_bids(contested)]
    if suit.is_major:
        three, four = Bid(3, suit), Bid(4, suit)
        rules += [
            partner_bids(three, accepts(four, 19)),
            shows(four, high_card_points(7, 40), shape(suit, 3, 13)),
            shows(three, shape(suit, 3, 13)),
        ]
    rules += [shows(cheapest(ps, new), shape(n)) for n, new in _by_length(unbid_suits(ps), 5)]
    if not suit.is_major:
        rules.append(shows(Bid(2, suit), shape(suit, 4, 13)))
    return [*rules, shows(Bid(1, NT))]


# 1D, 1H, 1S and 2C.


def _over_limited(ps, opening):
    """Opener has 11-16 points."""
    major = opening.suit if opening.suit.is_major else None
    theirs = _natural(ps)
    level = ps.contract.bid.level
    if ps.contract.bid.suit is None:
        return _over_notrump(ps, major)
    cue = None
    if theirs is not None and not ps.pair_state.have_shown_suit(theirs):
        cue = cheapest(ps, theirs)
        if cue > Bid(3, NT):
            cue = None
    rules = slams(ps)
    if major is not None:
        rules += _raises(ps, major, cue)
    rules += _new_suits(ps, level)
    rules += _takeout(ps, level)
    if opening == Bid(2, CLUBS) and level == 2:
        three = Bid(3, CLUBS)
        rules += [
            partner_bids(three, accepts(Bid(3, NT), 15)),
            shows(three, high_card_points(6, 10), shape(3, 13)),
        ]
    rules += _notrump(level)
    if cue is not None and major is None:
        rules += [forcing(cue, game_force, to_game=True), shows(cue, ANY_GAME)]
    if ps.contract.bid < Bid(3, NT):
        # Nothing else fits. Opener takes it for a takeout double.
        rules += [forcing(DOUBLE, answer_double), shows(DOUBLE, high_card_points(12, 40))]
    return [*rules, shows(PASS)]


def _raises(ps, major, cue):
    support = shape(major, 3, 13)
    simple, three, four = cheapest(ps, major), Bid(3, major), Bid(4, major)
    rules = [*to_play(four)]
    if simple > four:
        return []
    if simple == four:
        return [*rules, shows(four, ANY_GAME, support),
                shows(four, high_card_points(5, 40), shape(major, 4, 13), NOT_BALANCED)]
    if cue is not None:
        # Their suit invites game, or promises it if there is no room below game.
        invites = cue < three
        rules += [
            forcing(cue, partial(_after_cue_bid, major), trump=major, to_game=not invites),
            shows(cue, high_card_points(11 if invites else 13, 40), support),
        ]
    else:
        rules.append(shows(four, ANY_GAME, support))
    if simple == three:
        return [
            *rules,
            partner_bids(three, accepts(four, 14)),
            shows(three, high_card_points(8, 12), support),
        ]
    return [
        *rules,
        *to_play(three),
        partner_bids(simple, contested),
        shows(three, high_card_points(3, 6), shape(4, 13), NOT_BALANCED),
        shows(simple, high_card_points(6, 12 if cue is None else 10), support),
    ]


def _after_cue_bid(major, ps):
    """Responder has three cards in the major and 11+ points."""
    three, four = Bid(3, major), Bid(4, major)
    rules = [*slams(ps), partner_bids(four, contested)]
    if ps.is_valid_next_call(three):
        rules += [
            partner_bids(three, lambda ps: [
                *slams(ps), shows(four, ANY_GAME), shows(PASS),
            ]),
            shows(three, high_card_points(10, 13)),
        ]
    return [*rules, shows(four)]


def _new_suits(ps, level):
    """Forcing: at the one level 6+ points, at the two level 11+, and at the three level 13+
    and to game."""
    rules = []
    unbid = unbid_suits(ps)
    # One spade over one heart is five cards, because a double shows four.
    four_enough = len([suit for suit in unbid if suit.is_major]) == 2
    points = {1: high_card_points(6, 40), 2: high_card_points(11, 40), 3: ANY_GAME}
    for n, suit in _by_length(unbid, 4):
        bid = cheapest(ps, suit)
        if bid.level > 3 or (n == 4 and not (four_enough and bid.level == 1)):
            continue
        if bid.level == 3:
            rules.append(forcing(bid, game_force, to_game=True))
        else:
            rules.append(forcing(bid, contested))
        extra = []
        if n == 4:
            # With both majors a double is better.
            other = HEARTS if suit is SPADES else SPADES
            extra = [shape(other, 0, 3)]
        rules.append(shows(bid, points[bid.level], shape(n), *extra))
    return rules


def _takeout(ps, level):
    """The unbid majors, or the other two suits when there is no unbid major."""
    if not takeout_applies(ps):
        return []
    points = high_card_points({1: 6, 2: 8, 3: 10}[level], 40)
    unbid = unbid_suits(ps)
    majors = [suit for suit in unbid if suit.is_major]
    rules = [forcing(DOUBLE, answer_double, convention="Takeout")]
    if len(majors) == 1:
        rules.append(shows(DOUBLE, points, shape(majors[0], 4, 13)))
    elif majors:
        rules += [
            shows(DOUBLE, points, shape(HEARTS, 4, 13), shape(SPADES, 3, 13)),
            shows(DOUBLE, points, shape(SPADES, 4, 13), shape(HEARTS, 3, 13)),
        ]
    else:
        rules.append(shows(DOUBLE, points, *(shape(suit, 4, 13) for suit in unbid)))
    return rules


def _notrump(level):
    two, three = Bid(2, NT), Bid(3, NT)
    return [
        *to_play(three),
        partner_bids(two, accepts(three, 13)),
        shows(Bid(1, NT), high_card_points(7, 10), OPPS_STOPPED),
        shows(two, high_card_points(11, 12), OPPS_STOPPED),
        shows(three, ANY_GAME, OPPS_STOPPED),
    ]


def _over_notrump(ps, major):
    """They overcalled in no-trump: a double is for penalty, and the rest is weak."""
    values, weak = high_card_points(10, 40), high_card_points(4, 9)
    rules = [*to_play(DOUBLE), shows(DOUBLE, values)]
    if major is not None:
        raise_ = cheapest(ps, major)
        rules += [*to_play(raise_), shows(raise_, IS_NON_JUMP, weak, shape(3, 13))]
    if ps.contract.bid.level == 1:
        suits = [suit for suit in MAJORS + (DIAMONDS, CLUBS) if suit is not major]
        for n in range(13, 4, -1):
            for suit in suits:
                bid = Bid(2, suit)
                rules += [*to_play(bid), shows(bid, weak, shape(n))]
    return [*rules, shows(PASS)]
