"""The bidding after our 1C opening: 17+ points, or 18+ if balanced."""

from functools import partial

from bridgit.constraints import BALANCED, NOT_BALANCED, high_card_points, shape, top_honours
from bridgit.engine import partner_bids, shows
from bridgit.model import PASS, REDOUBLE, SUITS, Bid, Strain

from .fallback import MAJORS, MINORS
from .game_force import game_force, major_fits, notrump
from .interference import values
from .limited import limited
from .partnership import accepts, forcing, to_play

CLUBS, DIAMONDS, HEARTS, SPADES = SUITS
NT = Strain.NOTRUMP

# Responder.
NEGATIVE = high_card_points(0, 7)
POSITIVE = high_card_points(8, 40)
WEAK_TWO = high_card_points(4, 7)

# Opener after 1C-1D. A jump in a suit is forcing to game.
LIMITED = high_card_points(17, 21)
STRONG = high_card_points(22, 40)


def responses(ps):
    rules = [
        forcing(Bid(1, DIAMONDS), _after_negative, convention="Negative"),
        forcing(Bid(1, NT), _after_1nt, to_game=True),
        forcing(Bid(2, NT), game_force, to_game=True),
        *(partner_bids(Bid(2, major), partial(_after_weak_two, major)) for major in MAJORS),
    ]
    rules += _positive_suits()
    rules += [shows(Bid(2, major), WEAK_TWO, shape(6, 13)) for major in MAJORS]
    # Hands with a five-card major are gone by now.
    balanced = [BALANCED, shape(HEARTS, 2, 4), shape(SPADES, 2, 4)]
    rules += [
        shows(Bid(1, NT), high_card_points(8, 11), *balanced),
        shows(Bid(1, NT), high_card_points(14, 40), *balanced),
        shows(Bid(2, NT), high_card_points(12, 13), *balanced),
    ]
    for short in SUITS:
        bid = Bid(3, short)
        fours = [shape(suit, 4) for suit in SUITS if suit is not short]
        rules += [
            forcing(bid, partial(_after_three_suiter, short), to_game=True,
                    convention="4-4-4-1"),
            shows(bid, POSITIVE, shape(1), *fours),
        ]
    if ps.rho.doubled:
        rules += values(REDOUBLE)
        return [*rules, partner_bids(PASS, _after_weak_pass),
                shows(PASS, high_card_points(0, 4))]
    return [*rules, shows(Bid(1, DIAMONDS), NEGATIVE)]


def _positive_suits():
    """The longest suit, and the higher of two. A balanced hand with a long minor bids
    no-trump."""
    bids = [Bid(1, SPADES), Bid(1, HEARTS), Bid(2, DIAMONDS), Bid(2, CLUBS)]
    rules = [forcing(bid, game_force, to_game=True) for bid in bids]
    for length in range(13, 4, -1):
        for bid in bids:
            unbalanced = [] if bid.suit.is_major else [NOT_BALANCED]
            rules.append(shows(bid, POSITIVE, shape(length), *unbalanced))
    return rules


def _after_1nt(ps):
    """1C-1NT: a five-card suit, Stayman, or no-trump."""
    stayman = Bid(2, CLUBS)
    rules = [
        partner_bids(game_force),
        forcing(stayman, _game_forcing_stayman, to_game=True, convention="Stayman"),
        *(forcing(bid, game_force, to_game=True)
          for bid in (Bid(2, SPADES), Bid(2, HEARTS), Bid(2, DIAMONDS), Bid(3, CLUBS))),
        *major_fits(ps),
    ]
    for length in range(13, 4, -1):
        rules += [shows(Bid(2, major), shape(length)) for major in MAJORS]
    return [
        *rules,
        shows(stayman, shape(HEARTS, 4), shape(SPADES, 0, 4)),
        shows(stayman, shape(SPADES, 4), shape(HEARTS, 0, 4)),
        shows(Bid(2, DIAMONDS), NOT_BALANCED, shape(6, 13)),
        shows(Bid(3, CLUBS), NOT_BALANCED, shape(5, 13)),
        shows(Bid(2, DIAMONDS), NOT_BALANCED, shape(5)),
        *notrump(ps),
    ]


def _stayman_bids(level):
    no_major, hearts, spades = (Bid(level, suit) for suit in SUITS[1:])
    return no_major, hearts, spades, [
        shows(hearts, shape(4)),
        shows(spades, shape(4), shape(HEARTS, 0, 3)),
        shows(no_major, shape(HEARTS, 0, 3), shape(SPADES, 0, 3)),
    ]


def _game_forcing_stayman(ps):
    *bids, answers = _stayman_bids(2)
    return [*(forcing(bid, game_force, to_game=True) for bid in bids), *answers]


def _after_weak_two(major, ps):
    """1C-2H or 1C-2S: 4-7 points and six cards. A new suit is forcing to game."""
    support = shape(major, 2, 13)
    three, four = Bid(3, major), Bid(4, major)
    rules = [
        partner_bids(three, accepts(four, 6)),
        partner_bids(Bid(2, NT), accepts(Bid(3, NT), 6)),
        shows(Bid(6, major), high_card_points(29, 40), support),
        shows(four, high_card_points(20, 28), support),
        shows(three, high_card_points(18, 19), support),
    ]
    suits = [suit for suit in reversed(SUITS) if suit is not major]
    bids = [Bid(2 if suit > major else 3, suit) for suit in suits]
    rules += [forcing(bid, game_force, to_game=True) for bid in bids]
    for length in range(13, 4, -1):
        rules += [shows(bid, high_card_points(21, 40), shape(length)) for bid in bids]
    return [
        *rules,
        shows(Bid(3, NT), high_card_points(21, 40)),
        shows(Bid(2, NT), high_card_points(19, 20)),
        shows(PASS),
    ]


def _after_three_suiter(short, ps):
    """Responder has 4-4-4-1. Without a major fit a minor is only for hands with nothing in
    the short suit."""
    rules = [partner_bids(game_force)]
    no_major = [shape(major, 0, 3) for major in MAJORS if major is not short]
    nothing = [high_card_points(17, 24), top_honours(0, 0, suit=short)]
    for minor in MINORS:
        if minor is not short:
            rules.append(shows(Bid(5, minor), shape(5, 13), *nothing, *no_major))
    return [*rules, *game_force(ps)]


# After the negative 1D.


def _after_weak_pass(ps):
    """1C, doubled and passed back to opener: the double showed clubs and responder has 0-4
    points. As after 1D, but clubs are not bid: a hand with nothing else plays 1C doubled."""
    return [*_after_negative(ps, [suit for suit in SUITS if suit is not CLUBS]), shows(PASS)]


def _after_negative(ps, suits=SUITS):
    """No-trump first, also with 5-4-2-2 and a long minor. Then the longest suit. A 4-4-4-1
    hand bids a four-card minor."""
    semi_balanced = [shape(HEARTS, 2, 4), shape(SPADES, 2, 4),
                     shape(CLUBS, 2, 5), shape(DIAMONDS, 2, 5)]
    rules = [
        partner_bids(Bid(1, NT), _after_18_19),
        partner_bids(Bid(2, NT), _after_20_22),
        partner_bids(Bid(3, NT), _after_23_25),
        partner_bids(Bid(4, NT), accepts(Bid(6, NT), 7)),
        shows(Bid(1, NT), high_card_points(18, 19), *semi_balanced),
        shows(Bid(2, NT), high_card_points(20, 22), *semi_balanced),
        shows(Bid(3, NT), high_card_points(23, 25), *semi_balanced),
        shows(Bid(4, NT), high_card_points(26, 40), *semi_balanced),
    ]
    simple = {suit: Bid(1 if suit.is_major else 2, suit) for suit in reversed(suits)}
    for suit, bid in simple.items():
        rules += [
            partner_bids(bid, _after_major if suit.is_major else partial(_after_minor, suit)),
            forcing(Bid(bid.level + 1, suit), game_force, to_game=True),
        ]
    longest = [(length, suit) for length in range(13, 4, -1) for suit in simple]
    longest += [(4, suit) for suit in (CLUBS, DIAMONDS) if suit in suits]
    for length, suit in longest:
        bid = simple[suit]
        rules += [
            shows(Bid(bid.level + 1, suit), STRONG, shape(length)),
            shows(bid, LIMITED, shape(length)),
        ]
    return rules


def _after_major(ps):
    """1C-1D-1H or 1C-1D-1S: 17-21 points and five cards."""
    major = ps.partner.bid.suit
    rules = [partner_bids(limited), *major_fits(ps, forced=False)]
    if major is HEARTS:
        one_spade = Bid(1, SPADES)
        rules += [
            forcing(one_spade, limited),
            shows(one_spade, WEAK_TWO, shape(4, 13)),
        ]
    bids = [Bid(2, suit) for suit in reversed(SUITS) if suit < major]
    rules += [forcing(bid, limited) for bid in bids]
    for length in range(13, 4, -1):
        rules += [shows(bid, high_card_points(5, 7), shape(length)) for bid in bids]
    return [*rules, shows(Bid(1, NT), WEAK_TWO), shows(PASS)]


def _after_minor(minor, ps):
    """1C-1D-2C or 1C-1D-2D: 17-21 points, perhaps with a four-card major."""
    values = high_card_points(5, 7)
    hearts, spades, three = Bid(2, HEARTS), Bid(2, SPADES), Bid(3, minor)
    rules = [
        partner_bids(limited),
        forcing(hearts, limited),
        forcing(spades, limited),
        shows(spades, values, shape(5, 13)),
        shows(hearts, values, shape(4, 13)),
        shows(spades, values, shape(4)),
    ]
    if minor is CLUBS:
        diamonds = Bid(2, DIAMONDS)
        rules += [forcing(diamonds, limited), shows(diamonds, values, shape(5, 13))]
    return [
        *rules,
        shows(Bid(2, NT), high_card_points(6, 7), BALANCED),
        shows(three, WEAK_TWO, shape(4, 13)),
        shows(Bid(2, NT), high_card_points(6, 7)),
        shows(PASS),
    ]


def _after_18_19(ps):
    """1C-1D-1NT. Seven points are game and six invite."""
    stayman, values = Bid(2, CLUBS), high_card_points(6, 7)
    weak = [Bid(2, suit) for suit in (SPADES, HEARTS, DIAMONDS)]
    rules = [
        forcing(stayman, _invitational_stayman, convention="Stayman"),
        *_five_card_majors(values),
        *to_play(*weak),
        partner_bids(Bid(2, NT), accepts(Bid(3, NT), 19)),
        shows(stayman, values, shape(HEARTS, 4)),
        shows(stayman, values, shape(SPADES, 4)),
    ]
    for length in range(13, 4, -1):
        rules += [shows(bid, high_card_points(0, 5), shape(length)) for bid in weak]
    return [
        *rules,
        shows(Bid(3, NT), high_card_points(7, 7)),
        shows(Bid(2, NT), high_card_points(6, 6)),
        shows(PASS),
    ]


def _five_card_majors(range_):
    rules = []
    for major in MAJORS:
        bid = Bid(3, major)
        rules += [
            forcing(bid, partial(_after_five_card_major, major), to_game=True),
            shows(bid, range_, shape(5, 13)),
        ]
    return rules


def _after_five_card_major(major, ps):
    return [shows(Bid(4, major), shape(3, 4)), shows(Bid(3, NT), shape(major, 0, 2))]


def _invitational_stayman(ps):
    no_major, hearts, spades, answers = _stayman_bids(2)
    return [
        partner_bids(no_major, lambda ps: _six_or_seven(NT)),
        partner_bids(hearts, lambda ps: _six_or_seven(HEARTS)),
        partner_bids(spades, lambda ps: _six_or_seven(SPADES)),
        *answers,
    ]


def _six_or_seven(major):
    six, seven = high_card_points(6, 6), high_card_points(7, 7)
    rules = []
    if major is not NT:
        three, four = Bid(3, major), Bid(4, major)
        rules += [
            partner_bids(three, accepts(four, 19)),
            shows(four, seven, shape(4)),
            shows(three, six, shape(4)),
        ]
    # Without a heart fit responder has four spades.
    others = []
    after_2nt, after_3nt = accepts(Bid(3, NT), 19), lambda ps: [shows(PASS)]
    if major is HEARTS:
        spades = shape(SPADES, 4)
        others = [spades]
        after_2nt = lambda ps: [
            shows(Bid(4, SPADES), high_card_points(19, 19), spades),
            shows(Bid(3, SPADES), high_card_points(18, 18), spades),
            shows(Bid(3, NT), high_card_points(19, 19)),
            shows(PASS),
        ]
        after_3nt = lambda ps: [shows(Bid(4, SPADES), spades), shows(PASS)]
    return [
        *rules,
        partner_bids(Bid(2, NT), after_2nt),
        partner_bids(Bid(3, NT), after_3nt),
        shows(Bid(3, NT), seven, *others),
        shows(Bid(2, NT), six, *others),
    ]


def _after_20_22(ps):
    """1C-1D-2NT. Four points are game."""
    stayman = Bid(3, CLUBS)
    return [
        forcing(stayman, _stayman_over_2nt, to_game=True, convention="Stayman"),
        *_five_card_majors(WEAK_TWO),
        *to_play(Bid(3, NT)),
        *_long_majors(),
        shows(stayman, WEAK_TWO, shape(HEARTS, 4)),
        shows(stayman, WEAK_TWO, shape(SPADES, 4)),
        shows(Bid(3, NT), WEAK_TWO),
        shows(PASS),
    ]


def _long_majors():
    """With more than three points these hands bid 2H or 2S over 1C."""
    bids = [Bid(4, major) for major in MAJORS]
    return to_play(*bids) + [shows(bid, high_card_points(0, 3), shape(6, 13)) for bid in bids]


def _stayman_over_2nt(ps):
    no_major, hearts, spades, answers = _stayman_bids(3)
    three_notrump, four_spades = Bid(3, NT), Bid(4, SPADES)
    return [
        forcing(no_major, lambda ps: [*to_play(three_notrump), shows(three_notrump)]),
        forcing(hearts, lambda ps: [
            *to_play(Bid(4, HEARTS)),
            partner_bids(three_notrump, lambda ps: [shows(four_spades, shape(4)), shows(PASS)]),
            shows(Bid(4, HEARTS), shape(4)),
            shows(three_notrump, shape(SPADES, 4)),
        ]),
        forcing(spades, lambda ps: [
            *to_play(four_spades, three_notrump),
            shows(four_spades, shape(4)),
            shows(three_notrump),
        ]),
        *answers,
    ]


def _after_23_25(ps):
    return [*_long_majors(), shows(PASS)]
