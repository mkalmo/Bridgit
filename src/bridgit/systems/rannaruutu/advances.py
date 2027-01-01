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
    top_honours,
)
from bridgit.engine import Role, partner_bids, shows
from bridgit.model import DOUBLE, PASS, SUITS, Bid, Strain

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
    rules = [partner_bids(contested), *slams(ps), *to_play(four)]
    if suit.is_major:
        rules += [
            partner_bids(three, accepts(four, 12)),
            shows(four, high_card_points(3, 9), shape(5, 13), NOT_BALANCED),
            shows(four, high_card_points(14, 40), support),
            shows(three, high_card_points(11, 13), support),
        ]
    else:
        rules += [
            *to_play(three),
            shows(three, high_card_points(3, 6), shape(4, 13), NOT_BALANCED),
        ]
    rules.append(shows(two, high_card_points(6, 10), support))
    rules += _new_suits(ps, suit)
    rules += _notrump(8, 12, 15)
    if cue is not None:
        rules += [
            forcing(cue, game_force, to_game=True, convention="Stopper ask"),
            shows(cue, high_card_points(15, 40)),
        ]
    if not suit.is_major:
        rules.append(shows(three, high_card_points(11, 14), support))
    return [*rules, shows(PASS)]


def _new_suits(ps, overcalled):
    """Not forcing: 8+ points at the one level and 10+ at the two level."""
    rules = []
    for n, suit in _by_length([s for s in _unshown(ps) if s is not overcalled], 5):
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
    bid = ps.contract.bid
    suits, cue = _unshown(ps), _cue_bid(ps)
    majors = [major for major in MAJORS if major in suits]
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
    if ps.opening_bid.level == 2:
        # Over a weak two a jump in a minor would go past 3NT.
        jumps |= {suit: cheapest(ps, suit) for suit in MINORS if suit in suits}
    notrump = cheapest(ps, NT)
    rules = [shows(jumps[suit], INVITE, shape(n)) for n, suit in _by_length(majors, 4)]
    rules.append(shows(notrump, INVITE, OPPS_STOPPED))
    rules += [shows(jumps[suit], INVITE, shape(n)) for n, suit in _by_length(suits, 1)]
    return rules


def doubler_rebid(ps):
    """The doubler has 12-15 points and support, or 16+."""
    suit = ps.partner.bid.suit
    low = (ps.partner.public_summary.high_card_points or (0, 40))[0]
    invited = low >= 9
    # A bid over an opponent's bid was free, and shows 6 points.
    game = 14 if invited else 18 if low >= 6 else 21
    three_notrump = Bid(3, NT)
    rules = [partner_bids(contested), *slams(ps), *to_play(three_notrump)]
    if suit is not None:
        shown = ps.partner.public_summary.suits[suit].get_shape()[0]
        simple, support = cheapest(ps, suit), shape(suit, 3 if shown >= 5 else 4, 13)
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


# Doubles, when the next opponent bids.


def doubled_for_takeout(ps):
    """This hand's first call other than a pass was a takeout double, and it has not acted
    since."""
    actions = [details for details in ps.calls if details.call != PASS]
    return (
        ps.role is Role.OVERCALLER
        and len(actions) == 1
        and ps.last_call == DOUBLE
        and actions[0].properties is not None
        and actions[0].properties.forcing_1_round
    )


def over_their_bid(ps):
    """Partner doubled and the next opponent bid. Partner has another turn, so a weak hand
    passes: a bid shows 6-10 points, and 11 are enough for game."""
    bid = ps.contract.bid
    if bid.level > 3:
        return contested(ps)
    suits, cue = _unshown(ps), _cue_bid(ps)
    majors = [major for major in MAJORS if major in suits]
    free, strong = high_card_points(6, 10), high_card_points(11, 40)
    three_notrump = Bid(3, NT)
    rules = [partner_bids(doubler_rebid), *slams(ps), *to_play(three_notrump)]
    for major in majors:
        four = Bid(4, major)
        # Without room for their suit, four cards must do.
        rules += [*to_play(four), shows(four, strong, shape(5 if cue else 4, 13))]
    if bid.suit is None:
        rules += [*to_play(DOUBLE), shows(DOUBLE, strong)]
    if cue is not None:
        rules += [forcing(cue, game_force, to_game=True)]
        rules += [shows(cue, strong, shape(major, 4)) for major in majors]
    rules.append(shows(three_notrump, strong, OPPS_STOPPED))
    if cue is not None:
        rules.append(shows(cue, strong))
    for n, suit in _by_length(suits, 4):
        simple = cheapest(ps, suit)
        if simple.level <= (3 if n >= 5 else 2) and (n >= 5 or suit.is_major):
            rules.append(shows(simple, free, shape(n)))
    rules.append(shows(Bid(1, NT), high_card_points(7, 10), OPPS_STOPPED))
    return [*rules, shows(PASS)]


def strong_doubler(ps):
    """Partner passed over their bid and can have nothing. Partner does not know of extra
    strength, so a strong hand must act again."""
    bid = ps.contract.bid
    if bid.level > 3 or bid.suit is None and bid.level > 1:
        return contested(ps)
    if bid.suit is None:
        return [
            partner_bids(DOUBLE, after_penalty_double),
            shows(DOUBLE, high_card_points(18, 40)),
            shows(PASS),
        ]
    rules = [partner_bids(contested)]
    for n, suit in _by_length(_unshown(ps), 5):
        simple = cheapest(ps, suit)
        if simple.level <= 3:
            rules.append(shows(simple, high_card_points(17, 21), shape(n)))
    return [
        *rules,
        forcing(DOUBLE, _after_second_double, convention="Takeout"),
        shows(DOUBLE, high_card_points(18, 40), shape(bid.suit, 0, 4)),
        shows(PASS),
    ]


def _after_second_double(ps):
    """Partner has 18+ points. Every hand has a call."""
    theirs, suits = ps.contract.bid.suit, _unshown(ps)
    game, three_notrump = high_card_points(7, 40), Bid(3, NT)
    rules = [
        partner_bids(doubler_rebid),
        *to_play(three_notrump),
        shows(PASS, shape(theirs, 5, 13)),
        shows(PASS, shape(theirs, 4), top_honours(2, suit=theirs)),
    ]
    for n, major in _by_length([major for major in MAJORS if major in suits], 4):
        four = Bid(4, major)
        rules += [*to_play(four), shows(four, game, shape(n))]
    rules.append(shows(three_notrump, game, OPPS_STOPPED))
    rules += [shows(cheapest(ps, suit), shape(n)) for n, suit in _by_length(suits, 1)]
    return [*rules, shows(cheapest(ps, NT))]
