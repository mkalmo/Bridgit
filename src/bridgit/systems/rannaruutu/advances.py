"""The answers to partner's overcall or double, and what the overcaller does next."""

from functools import partial

from bridgit.constraints import (
    NOT_BALANCED,
    OPPS_STOPPED,
    RuleOf9,
    high_card_points,
    longer_or_equal_to,
    longer_than,
    shape,
)
from bridgit.engine import partner_bids, shows
from bridgit.model import PASS, SUITS, Bid, Strain

from . import drury, lebensohl
from .compete import cheapest, contested
from .fallback import MAJORS, MINORS, slams
from .game_force import game_force
from .partnership import accepts, forcing, to_play

CLUBS, DIAMONDS, HEARTS, SPADES = SUITS
NT = Strain.NOTRUMP

LOW = high_card_points(0, 8)
INVITE = high_card_points(9, 11)
STRONG = high_card_points(12, 40)


def _by_length(suits, shortest):
    """Pairs of a length and a suit: the longest first, and the higher of two."""
    return [(n, suit) for n in range(13, shortest - 1, -1) for suit in sorted(suits)[::-1]]


def _unshown(ps):
    """The suits the opponents have not shown."""
    return [suit for suit in SUITS if not ps.opps_pair_state.have_shown_suit(suit)]


def _cue_bid(ps):
    """The cheapest bid in the suit they bid last, below 3NT, or None."""
    shown = ps.opps_pair_state.shown_suits
    bid = cheapest(ps, shown[-1]) if shown else None
    return bid if bid is not None and bid < Bid(3, NT) else None


# Overcalls in a suit.


def after_overcall(suit, ps):
    """At the one level partner has 8-15 points and five cards."""
    bid = ps.partner.bid
    if bid.level > 1:
        return _after_high_overcall(suit, ps)
    two, three, four = (Bid(level, suit) for level in (2, 3, 4))
    support, cue = shape(suit, 3, 13), _cue_bid(ps)
    invite_or_better = high_card_points(11, 40)
    rules = [partner_bids(contested), *slams(ps), *to_play(three, four)]
    if suit.is_major:
        rules.append(
            shows(four, high_card_points(3, 9), shape(5, 13), NOT_BALANCED)
        )
        if not ps.opps_pair_state.have_shown_suit(CLUBS):
            rules += drury.ask(suit, invite_or_better, good=12)
        elif cue is not None:
            rules += [
                forcing(cue, partial(_after_support, suit), trump=suit),
                shows(cue, invite_or_better, support),
            ]
    rules += [
        shows(three, high_card_points(3, 6), shape(4, 13), NOT_BALANCED),
        shows(two, high_card_points(6, 10), support),
    ]
    rules += _new_suits(ps, suit)
    rules += _notrump(8, 12, 15)
    if cue is not None and not (suit.is_major and cue == Bid(2, CLUBS)):
        rules += [
            forcing(cue, game_force, to_game=True, convention="Stopper ask"),
            shows(cue, high_card_points(15, 40)),
        ]
    if not suit.is_major:
        rules.append(shows(three, high_card_points(11, 14), support))
    return [*rules, shows(PASS)]


def _after_support(major, ps):
    """Their suit showed 11+ points and three cards in the overcaller's major."""
    three, four = Bid(3, major), Bid(4, major)
    simple = cheapest(ps, major)
    after = partner_bids(simple, lambda ps: [
        *slams(ps),
        partner_bids(three, accepts(four, 10)),
        shows(four, high_card_points(14, 40)),
        shows(three, high_card_points(12, 13)),
        shows(PASS),
    ])
    return [*slams(ps), *to_play(four), after,
            shows(simple, high_card_points(0, 11)), shows(four)]


def _new_suits(ps, overcalled):
    """Not forcing: 8+ points at the one level and 10+ at the two level."""
    rules = []
    for n, suit in _by_length([s for s in _unshown(ps) if s is not overcalled], 5):
        # Two clubs is Drury over a major.
        if overcalled.is_major and suit is CLUBS:
            continue
        rules += [
            shows(Bid(1, suit), high_card_points(8, 40), shape(n)),
            shows(Bid(2, suit), high_card_points(10, 40), shape(n)),
        ] if ps.is_valid_next_call(Bid(1, suit)) else [
            shows(Bid(2, suit), high_card_points(10, 40), shape(n)),
        ]
    return rules


def _notrump(one, two, three):
    """No-trump from these points, with a stopper."""
    invite, game = Bid(2, NT), Bid(3, NT)
    return [
        *to_play(game),
        partner_bids(invite, accepts(game, 25 - two)),
        shows(Bid(1, NT), high_card_points(one, two - 1), OPPS_STOPPED),
        shows(invite, high_card_points(two, three - 1), OPPS_STOPPED),
        shows(game, high_card_points(three, 40), OPPS_STOPPED),
    ]


def _after_high_overcall(suit, ps):
    """At the two level or higher partner has 11-15 points, or 8+ and six cards."""
    level = ps.partner.bid.level
    three, four = Bid(3, suit), Bid(4, suit)
    support, cue = shape(suit, 3, 13), _cue_bid(ps)
    rules = [partner_bids(contested), *slams(ps)]
    if suit.is_major:
        rules += [*to_play(four), shows(four, high_card_points(13, 40), support)]
    if level == 2:
        rules += [
            partner_bids(three, accepts(four if suit.is_major else Bid(3, NT), 13)),
            shows(three, high_card_points(9, 12), support),
        ]
    for n, other in _by_length([s for s in _unshown(ps) if s is not suit], 5):
        bid = cheapest(ps, other)
        if bid < Bid(3, NT):
            points = high_card_points(10 if bid.level == 2 else 13, 40)
            rules += [forcing(bid, contested), shows(bid, points, shape(n))]
    rules += _notrump(8, 11, 13)
    if cue is not None:
        rules += [forcing(cue, game_force, to_game=True), shows(cue, high_card_points(14, 40))]
    return [*rules, shows(PASS)]


# No-trump overcalls.


def after_balancing_1nt(ps):
    """Partner has 12-15 points in the fourth seat."""
    three = Bid(3, NT)
    game = high_card_points(12, 40)
    rules = [*slams(ps), *to_play(three), partner_bids(Bid(2, NT), accepts(three, 14))]
    suits = _unshown(ps)
    for n, suit in _by_length(suits, 5):
        two = Bid(2, suit)
        if suit.is_major:
            jump = Bid(3, suit)
            rules += [
                forcing(jump, partial(_three_card_support, suit), to_game=True),
                shows(jump, game, shape(n)),
            ]
        rules += [*to_play(two), shows(two, high_card_points(0, 9), shape(n))]
    return [
        *rules,
        shows(three, game),
        shows(Bid(2, NT), high_card_points(10, 11)),
        shows(PASS),
    ]


def after_2nt(ps):
    """Partner has 16-18 points over their weak two."""
    game = high_card_points(8, 40)
    rules = [*slams(ps), *to_play(Bid(3, NT))]
    for major in MAJORS:
        if major in _unshown(ps):
            three, four = Bid(3, major), Bid(4, major)
            rules += [
                *to_play(four),
                forcing(three, partial(_three_card_support, major), to_game=True),
                shows(four, high_card_points(6, 40), shape(6, 13)),
                shows(three, game, shape(5)),
            ]
    return [*rules, shows(Bid(3, NT), game), shows(PASS)]


def after_3nt(ps):
    majors = [major for major in MAJORS if major in _unshown(ps)]
    return [
        *slams(ps),
        *to_play(*(Bid(4, major) for major in majors)),
        *(shows(Bid(4, major), shape(6, 13)) for major in majors),
        shows(PASS),
    ]


def _three_card_support(major, ps):
    return [shows(Bid(4, major), shape(3, 13)), shows(Bid(3, NT))]


# Two suits.


def after_michaels(theirs, major, ps):
    """Partner has 8+ points, five cards in the other major and five in a minor."""
    cue, minor_ask, three_notrump = Bid(3, theirs), Bid(2, NT), Bid(3, NT)
    simple, four = cheapest(ps, major), Bid(4, major)
    jump = Bid(simple.level + 1, major)
    support = shape(major, 3, 13)
    rules = [
        *slams(ps),
        partner_bids(simple, _after_michaels_answer),
        *to_play(jump, four, three_notrump, Bid(3, CLUBS), Bid(3, DIAMONDS)),
        forcing(cue, partial(_after_michaels_cue, major), trump=major),
        forcing(minor_ask, _bid_minor),
        shows(cue, high_card_points(11, 40), support),
        shows(jump, high_card_points(3, 8), shape(4, 13), NOT_BALANCED),
        shows(simple, high_card_points(0, 10), support),
        shows(three_notrump, high_card_points(15, 40), OPPS_STOPPED),
    ]
    rules += [
        shows(Bid(3, minor), high_card_points(0, 14), shape(6, 13)) for minor in (CLUBS, DIAMONDS)
    ]
    return [
        *rules,
        shows(minor_ask, shape(CLUBS, 3, 13), shape(DIAMONDS, 3, 13)),
        shows(simple, shape(2, 13)),
        shows(minor_ask),
    ]


def _after_michaels_answer(ps):
    """Partner has at most ten points."""
    major = ps.partner.bid.suit
    rules = [shows(Bid(4, major), high_card_points(18, 40))]
    if ps.partner.bid.level == 2:
        rules.append(shows(Bid(3, major), high_card_points(15, 17)))
    return [*rules, shows(PASS)]


def _after_michaels_cue(major, ps):
    three, four = Bid(3, major), Bid(4, major)
    rules = [*slams(ps), *to_play(four)]
    if ps.is_valid_next_call(three):
        rules += [
            partner_bids(three, accepts(four, 14)),
            shows(three, high_card_points(8, 11)),
        ]
    return [*rules, shows(four)]


def _bid_minor(ps):
    three_notrump = Bid(3, NT)
    rules = []
    for minor in MINORS:
        bid = Bid(3, minor)
        rules += [
            partner_bids(bid, lambda ps, minor=minor: [
                *slams(ps),
                *to_play(three_notrump, Bid(5, minor)),
                shows(three_notrump, high_card_points(15, 40), OPPS_STOPPED),
                shows(Bid(5, minor), high_card_points(14, 40), shape(4, 13)),
                shows(PASS),
            ]),
            shows(bid, shape(5, 13)),
        ]
    return rules


def after_4nt(ps):
    """Both minors."""
    clubs, diamonds = Bid(5, CLUBS), Bid(5, DIAMONDS)
    return [
        *to_play(clubs, diamonds),
        shows(diamonds, longer_than(CLUBS)),
        shows(clubs, longer_or_equal_to(DIAMONDS)),
    ]


def after_both_majors(ps):
    """Partner has 8-15 points and at least 5-4."""
    rules = [*slams(ps)]
    for points, level in (((13, 40), 4), ((10, 12), 3)):
        for major in MAJORS:
            bid = Bid(level, major)
            rules += to_play(bid) if level == 4 else [
                partner_bids(bid, accepts(Bid(4, major), 13)),
            ]
            rules.append(shows(bid, high_card_points(*points), shape(4, 13)))
    diamonds, hearts, spades = (Bid(2, suit) for suit in SUITS[1:])
    return [
        *rules,
        *to_play(diamonds, hearts, spades, Bid(3, NT)),
        shows(Bid(3, NT), high_card_points(16, 40)),
        shows(PASS, shape(CLUBS, 6, 13), shape(HEARTS, 0, 2), shape(SPADES, 0, 2)),
        shows(diamonds, shape(6, 13), shape(HEARTS, 0, 2), shape(SPADES, 0, 2)),
        shows(spades, longer_than(HEARTS)),
        shows(hearts),
    ]


# Doubles.


def after_penalty_double(ps):
    """Of 1NT, with 16+ points. A weak hand with a long suit takes it out."""
    rules = to_play(*(Bid(2, suit) for suit in SUITS))
    rules += [
        shows(Bid(2, suit), high_card_points(0, 5), shape(n)) for n, suit in _by_length(SUITS, 5)
    ]
    return [*rules, shows(PASS)]


def after_double_of_1c(ps):
    """Partner has 8-15 points and five clubs."""
    rules = [partner_bids(contested)]
    for n, suit in _by_length(SUITS[1:], 5):
        rules.append(shows(Bid(1, suit), high_card_points(8, 40), shape(n)))
    return [
        *rules,
        *to_play(Bid(3, CLUBS)),
        shows(Bid(3, CLUBS), high_card_points(4, 10), shape(4, 13), NOT_BALANCED),
        shows(Bid(2, CLUBS), high_card_points(5, 12), shape(3, 13)),
        shows(Bid(1, NT), high_card_points(8, 12)),
        shows(PASS),
    ]


def after_high_double(ps):
    """Of a four-level bid. Partner has 14+ points and is short in their suit."""
    rules = [partner_bids(lambda ps: [*slams(ps), shows(PASS)])]
    rules += [
        shows(bid, shape(n)) for n, suit in _by_length(_unshown(ps), 5)
        if (bid := cheapest(ps, suit)).level <= (4 if n == 5 else 5)
    ]
    return [*rules, shows(PASS)]


def after_double(ps):
    """A takeout double up to the three level. Every hand has a call: 0-8 points without a
    jump, 9-11 with one or in no-trump, and 12+ game or their suit."""
    bid, opening = ps.contract.bid, ps.opening_bid
    suits, cue = _unshown(ps), _cue_bid(ps)
    majors = [major for major in MAJORS if major in suits]
    if opening == bid and bid.level == 2 and bid.suit is not CLUBS and bid.suit not in suits:
        return lebensohl.after_double(bid.suit, doubler_rebid, ps)
    three_notrump = Bid(3, NT)
    rules = [partner_bids(doubler_rebid), *to_play(three_notrump)]
    if bid.suit not in suits:
        rules.append(shows(PASS, shape(bid.suit, 5, 13), RuleOf9()))
    high = bid.level == 3
    # Opposite a double of a three-level bid there is no room to invite.
    strong = high_card_points(9, 40) if high else STRONG
    for major in majors:
        four = Bid(4, major)
        rules += [*to_play(four), shows(four, strong, shape(4 if high else 5, 13))]
    if cue is not None:
        rules += [forcing(cue, game_force, to_game=True)]
        rules += [shows(cue, strong, shape(major, 4)) for major in majors]
    rules.append(shows(three_notrump, strong, OPPS_STOPPED))
    if cue is not None:
        rules.append(shows(cue, strong))
    if not high:
        rules += _invitations(ps, suits, majors)
    rules += [
        shows(cheapest(ps, suit), high_card_points(0, 11) if high else LOW, shape(n))
        for n, suit in _by_length(suits, 1)
    ]
    # Too strong for the rest, without a stopper or a suit.
    return [*rules, shows(three_notrump)]


def _invitations(ps, suits, majors):
    jumps = {suit: Bid(cheapest(ps, suit).level + 1, suit) for suit in suits}
    notrump = cheapest(ps, NT)
    rules = [shows(jumps[suit], INVITE, shape(n)) for n, suit in _by_length(majors, 4)]
    rules.append(shows(notrump, INVITE, OPPS_STOPPED))
    rules += [shows(jumps[suit], INVITE, shape(n)) for n, suit in _by_length(suits, 1)]
    return rules


def doubler_rebid(ps):
    """The doubler has 12-15 points and support, or 16+."""
    suit = ps.partner.bid.suit
    invited = (ps.partner.public_summary.high_card_points or (0, 40))[0] >= 9
    game = 14 if invited else 21
    three_notrump = Bid(3, NT)
    rules = [partner_bids(contested), *slams(ps), *to_play(three_notrump)]
    if suit is not None:
        simple, support = cheapest(ps, suit), shape(suit, 4, 13)
        if suit.is_major:
            four = Bid(4, suit)
            rules += [*to_play(four), shows(four, high_card_points(game, 40), support)]
        if not invited:
            jump = Bid(simple.level + 1, suit)
            if jump.level <= 3:
                rules.append(shows(jump, high_card_points(19, 20), support))
            if simple.level <= 3:
                rules.append(shows(simple, high_card_points(16, 20), support))
    for n, own in _by_length([s for s in _unshown(ps) if s is not suit], 5):
        bid = cheapest(ps, own)
        if bid < three_notrump:
            rules += [
                forcing(bid, contested) if invited else partner_bids(bid, contested),
                shows(bid, high_card_points(16, 40), shape(n)),
            ]
    rules.append(shows(three_notrump, high_card_points(max(game, 15), 40), OPPS_STOPPED))
    if not invited:
        notrump = cheapest(ps, NT)
        if notrump < three_notrump:
            rules.append(shows(notrump, high_card_points(18, 20), OPPS_STOPPED))
    if suit is not None and suit.is_major and invited:
        rules.append(shows(Bid(4, suit), high_card_points(15, 40), shape(suit, 3, 13)))
    return [*rules, shows(PASS)]
