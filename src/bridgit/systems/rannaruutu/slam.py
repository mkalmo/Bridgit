"""Asking for key cards with 4NT, and for aces with 4C over 1NT.

Both start two points below what a slam needs on points alone: with a fit those slams are good
unless two key cards are missing. With that many points three can not be missing, so the asker
always knows which of the two numbers an answer means.
"""

from functools import partial

from bridgit.constraints import KeyCards, aces, high_card_points, pair_aces, pair_key_cards, shape
from bridgit.engine import PositionCalls, partner_bids, properties, shows
from bridgit.model import DOUBLE, PASS, REDOUBLE, SUITS, Bid, Strain

from .partnership import fit, forcing, to_play, together

CLUBS, DIAMONDS, HEARTS, SPADES = SUITS
NT = Strain.NOTRUMP

# High card points of the two hands together.
SLAM = (33, 40)
ASK = (31, 40)
GRAND_SLAM = (37, 40)

# Responder's points for Gerber, opposite 15 or more.
GERBER = high_card_points(16, 40)


def key_card_suit(ps):
    """The major that 4NT asks about, or None if 4NT is natural: a fit that both have shown, or
    else the suit of partner's last bid if that showed five cards."""
    def shown(position, suit):
        return position.public_summary.suits[suit].get_shape()[0]

    for major in (SPADES, HEARTS):
        if shown(ps, major) + shown(ps.partner, major) >= 8:
            return major
    suit = ps.partner.bid.suit if ps.partner.bid is not None else None
    if suit in (HEARTS, SPADES) and shown(ps.partner, suit) >= 5:
        return suit
    return None


def major_slam(ps, major):
    """With a fit: the key card ask, or six at once if 4NT would not be understood."""
    ask, support = Bid(4, NT), fit(ps, major)
    if major is key_card_suit(ps) and ps.is_valid_next_call(ask):
        return [
            properties(ask, partial(_answer_key_cards, major), forcing_1_round=True, trump=major,
                       convention="RKCB"),
            shows(ask, together(ps, ASK), support),
        ]
    return [shows(Bid(6, major), together(ps, SLAM), support)]


def _answer_key_cards(trumps, ps):
    """If they bid or double, the first two answers are DOPI or ROPI. Over 5NT and higher there is
    no room for the others."""
    theirs = ps.rho.bid
    if theirs is not None and theirs > Bid(5, SPADES):
        return ps.pair_state.system.get_position_calls(ps)
    if theirs is not None:
        answers = [DOUBLE, PASS, *_steps(theirs, 2)]
    elif ps.rho.doubled:
        answers = [REDOUBLE, PASS, *_steps(Bid(4, NT), 2)]
    else:
        answers = _steps(Bid(4, NT), 4)
    asks = theirs is None and not ps.rho.doubled
    after = partial(_after_key_cards, trumps, asks)
    zero, one, two, two_and_queen = answers
    return PositionCalls(ps).add_rules([
        *(partner_bids(call, after) for call in answers),
        shows(zero, KeyCards(trumps, None, 0, 3)),
        shows(one, KeyCards(trumps, None, 1, 4)),
        shows(two, KeyCards(trumps, False, 2, 5)),
        shows(two_and_queen, KeyCards(trumps, True, 2, 5)),
    ])


def _steps(bid, count):
    """The next bids above this one."""
    strains = (*SUITS, NT)
    first = (bid.level - 1) * 5 + strains.index(bid.strain) + 1
    return [Bid(n // 5 + 1, strains[n % 5]) for n in range(first, first + count)]


def _after_key_cards(trumps, asks, ps):
    """A small slam needs four key cards and the queen, or all five. If the queen can be missing
    and there is no room to ask, it is hoped for. `asks` is whether there is a queen ask."""
    five, six, seven = (Bid(level, trumps) for level in (5, 6, 7))
    all_five, grand = pair_key_cards(trumps, None, 5), together(ps, GRAND_SLAM)
    have_queen, no_queen = (KeyCards(trumps, have, *range(6)) for have in (True, False))
    partners_queen = ps.partner.public_summary.suits[trumps].have_queen
    rules = [
        *to_play(DOUBLE, five, six, seven),
        shows(seven, grand, all_five, *([] if partners_queen else [have_queen])),
    ]
    if asks and partners_queen is None:
        ask = next(bid for bid in _steps(ps.contract.bid, 2) if bid.suit is not trumps)
        rules += [
            forcing(ask, partial(_queen_answers, trumps), convention="Queen ask"),
            shows(ask, no_queen, all_five, grand),
        ]
        # The answer that denies the queen must leave room to stop.
        if _steps(ask, 1)[0] <= five:
            rules.append(shows(ask, no_queen, pair_key_cards(trumps, None, 4)))
    return [
        *rules,
        shows(six, pair_key_cards(trumps, True, 4, 5)),
        shows(six, all_five),
        *(_defend(ps) if ps.is_opponents_contract else _stop(ps, five, six)),
    ]


def _queen_answers(trumps, ps):
    no, yes = _steps(ps.contract.bid, 2)
    return [
        *(partner_bids(bid, partial(_after_key_cards, trumps, False)) for bid in (no, yes)),
        shows(no, KeyCards(trumps, False, *range(6))),
        shows(yes, KeyCards(trumps, True, *range(6))),
    ]


def _defend(ps):
    """They bid over 4NT, and there is no slam."""
    return [shows(DOUBLE if ps.is_valid_next_call(DOUBLE) else PASS)]


def _stop(ps, *bids):
    """Leaves the answer in if it is the contract wanted, or else the first bid still legal."""
    if ps.contract.bid == bids[0]:
        return [shows(PASS)]
    return [shows(next(bid for bid in bids if ps.is_valid_next_call(bid)))]


# Gerber: only 4C over 1NT, by a hand with a six-card suit.


def gerber():
    ask = Bid(4, CLUBS)
    return [
        forcing(ask, _ace_answers, convention="Gerber"),
        *(shows(ask, GERBER, shape(suit, 6, 13)) for suit in SUITS),
    ]


def _ace_answers(ps):
    answers = [Bid(4, suit) for suit in (DIAMONDS, HEARTS, SPADES)]
    return [
        *(partner_bids(bid, _after_aces) for bid in answers),
        shows(answers[0], aces(0, 3)),
        shows(answers[1], aces(1, 4)),
        shows(answers[2], aces(2)),
    ]


def _after_aces(ps):
    """Opener has two cards or more in the suit."""
    rules = to_play(*(Bid(level, strain) for level in (4, 5, 6) for strain in (*SUITS, NT)))
    # The longest suit, and of two the higher.
    lengths = [(length, suit) for length in range(13, 5, -1) for suit in reversed(SUITS)]
    rules += [shows(Bid(6, suit), pair_aces(3, 4), shape(suit, length))
              for length, suit in lengths]
    for length, suit in lengths:
        stops = (Bid(4, suit), Bid(5, suit)) if suit.is_major else (Bid(4, NT),)
        rules += [shows(rule.call, shape(suit, length)) for rule in _stop(ps, *stops)]
    return rules
