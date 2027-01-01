"""The bidding once both sides are in it, for every call without rules of its own.

It is natural: raises and no-trump by the points of the two hands together, takeout doubles up
to 3C, and penalty doubles above that and in game-forcing auctions.
"""

from functools import partial

from bridgit.constraints import OPPS_STOPPED, high_card_points, shape, top_honours
from bridgit.engine import partner_bids, shows
from bridgit.model import DOUBLE, PASS, SUITS, Bid, Strain

from .fallback import MAJORS, SLAM, below_game, in_game, slams
from .game_force import game_force, major_fits, new_suits
from .partnership import forcing, to_play, together

CLUBS, DIAMONDS, HEARTS, SPADES = SUITS
NT = Strain.NOTRUMP

# The highest contract that is doubled for takeout.
TAKEOUT_LIMIT = Bid(3, CLUBS)

# High card points of the two hands together.
GAME = (25, 40)
INVITE = (22, 24)
INVITE_OR_BETTER = (22, 40)
PENALTY = (24, 40)


def opponents_have_bid(ps):
    return any(d.call != PASS for them in (ps.lho, ps.rho) for d in them.calls)


def can_pass(ps):
    """The right-hand opponent has bid, so partner has another turn whatever this hand does."""
    return not (ps.rho.passed or ps.rho.doubled)


def cheapest(ps, strain):
    """The lowest legal bid in the strain, or None."""
    return next((bid for level in range(1, 8)
                 if ps.is_valid_next_call(bid := Bid(level, strain))), None)


def unbid_suits(ps):
    return [
        suit for suit in SUITS
        if not ps.pair_state.have_shown_suit(suit) and not ps.opps_pair_state.have_shown_suit(suit)
    ]


def takeout_applies(ps):
    bid = ps.contract.bid
    return bid <= TAKEOUT_LIMIT and bid.suit is not None and len(unbid_suits(ps)) >= 2


def contested(ps):
    if ps.pair_state.forced_to_game and not in_game(ps):
        return _forced_to_game(ps)
    rules = slams(ps)
    if not in_game(ps):
        rules += below_game(ps)
        if ps.is_opponents_contract:
            rules += _strong_club_suits(ps) + _doubles(ps)
    return [*rules, shows(PASS)]


def _strong_club_suits(ps):
    """Opener has shown no suit with 1C and partner has passed: a good suit is bid at once, with
    a jump from 21 points and six cards. A double is for hands without one, and for 22+ that
    can not jump."""
    if [details.call for details in ps.calls] != [Bid(1, CLUBS)] or not ps.partner.passed:
        return []
    rules = []
    for length in range(13, 4, -1):
        for suit in reversed(unbid_suits(ps)):
            bid = cheapest(ps, suit)
            strongest = 21
            if length >= 6 and bid.level <= 2:
                jump = Bid(bid.level + 1, suit)
                rules += [
                    partner_bids(jump, partial(_after_strong_jump, suit)),
                    shows(jump, high_card_points(21, 40), shape(length)),
                ]
                strongest = 20
            # Five cards are enough in a major at the two level.
            if bid.level <= (3 if length >= 6 else 2 if suit.is_major else 0):
                rules.append(shows(bid, high_card_points(17, strongest), shape(length)))
    return rules


def _after_strong_jump(suit, ps):
    """Opener has 21+ points and six cards, and this hand passed over their bid: it goes on to
    game if it has something to add."""
    rules = []
    if suit.is_major:
        four = Bid(4, suit)
        rules += [
            shows(four, shape(suit, 4, 13)),
            shows(four, high_card_points(3, 40), shape(suit, 2, 3)),
        ]
    return [*rules, shows(Bid(3, NT), high_card_points(4, 40), OPPS_STOPPED), shows(PASS)]


def _doubles(ps):
    """Partner has shown something, or this hand would have doubled before."""
    bid = ps.contract.bid
    if takeout_applies(ps):
        if ps.partner.passed:
            points = high_card_points(11 if ps.contract.pass_ends_auction else 15, 40)
        else:
            points = together(ps, INVITE_OR_BETTER, own=10)
        return [
            forcing(DOUBLE, answer_double, convention="Takeout"),
            *_opener_doubles_after_negative(ps),
            shows(DOUBLE, points, shape(bid.suit, 0, 2)),
        ]
    rules = to_play(DOUBLE)
    if bid.suit is not None:
        rules.append(shows(DOUBLE, together(ps, PENALTY, own=6), shape(bid.suit, 4, 13)))
    if bid.level >= 4 or bid.suit is None:
        rules.append(shows(DOUBLE, together(ps, PENALTY, own=10)))
    return rules


def _opener_doubles_after_negative(ps):
    """After 1C-1D and their bid: four cards in an unbid major are enough, whatever the length
    in their suit."""
    if ([details.call for details in ps.calls] != [Bid(1, CLUBS)]
            or ps.partner.bid != Bid(1, DIAMONDS)):
        return []
    return [shows(DOUBLE, high_card_points(17, 40), shape(major, 4, 13))
            for major in MAJORS if major in unbid_suits(ps)]


def _forced_to_game(ps):
    """A pass over their bid is forcing: partner then doubles or bids on."""
    if not ps.is_opponents_contract:
        return game_force(ps)
    trumps = ps.contract.bid.suit
    rules = [*to_play(DOUBLE), partner_bids(game_force)]
    if trumps is not None:
        rules.append(shows(DOUBLE, shape(trumps, 4, 13), top_honours(1, suit=trumps)))
    rules += major_fits(ps)
    rules += new_suits(ps)
    # The bids above that are not game stay forcing.
    rules += [forcing(Bid(level, suit), game_force, to_game=True)
              for level in (1, 2, 3) for suit in SUITS]
    rules += [
        shows(Bid(6, NT), together(ps, SLAM), OPPS_STOPPED),
        shows(Bid(3, NT), OPPS_STOPPED),
    ]
    return [*rules, shows(PASS if can_pass(ps) else DOUBLE)]


def answer_double(ps):
    """To partner's takeout double when our side has bid before. There is a call for every hand.

    The points for game and for a jump are counted opposite what partner has shown.
    """
    theirs = ps.contract.bid.suit
    game, invite = together(ps, GAME), together(ps, INVITE)
    rules = [
        partner_bids(contested),
        *slams(ps),
        shows(PASS, shape(theirs, 5, 13)),
        shows(PASS, shape(theirs, 4), top_honours(2, suit=theirs)),
    ]
    new = unbid_suits(ps)[::-1]
    for major in MAJORS:
        if major in new:
            bid = cheapest(ps, major)
            rules.append(shows(Bid(4, major), game, shape(4, 13)))
            if bid.level < 3:
                rules.append(shows(Bid(bid.level + 1, major), invite, shape(4, 13)))
            rules.append(shows(bid, shape(4, 13)))
    rules.append(shows(Bid(3, NT), game, OPPS_STOPPED))
    own = [suit for suit in SUITS if ps.pair_state.first_to_show(suit) is ps]
    rules += [shows(cheapest(ps, suit), shape(6, 13)) for suit in own]
    notrump = cheapest(ps, NT)
    if notrump.level == 1:
        rules.append(shows(notrump, OPPS_STOPPED))
    rules += [shows(cheapest(ps, suit), shape(4, 13)) for suit in new if not suit.is_major]
    rules += [shows(cheapest(ps, suit), shape(5)) for suit in own]
    return [*rules, shows(notrump)]
