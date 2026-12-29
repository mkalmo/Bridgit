"""The bidding once both sides are in it, for every call without rules of its own.

It is natural: raises and no-trump by the points of the two hands together, takeout doubles up
to 3C, and penalty doubles above that and in game-forcing auctions.
"""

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
            rules += _doubles(ps)
    return [*rules, shows(PASS)]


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
            shows(DOUBLE, points, shape(bid.suit, 0, 2)),
        ]
    rules = to_play(DOUBLE)
    if bid.suit is not None:
        rules.append(shows(DOUBLE, together(ps, PENALTY, own=6), shape(bid.suit, 4, 13)))
    if bid.level >= 4 or bid.suit is None:
        rules.append(shows(DOUBLE, together(ps, PENALTY, own=10)))
    return rules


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
