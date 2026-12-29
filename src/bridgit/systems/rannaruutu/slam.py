"""Asking for key cards with 4NT, and for aces with 4C over 1NT.

Both start two points below what a slam needs on points alone: with a fit those slams are good
unless two key cards are missing. With that many points three can not be missing, so the asker
always knows which of the two numbers an answer means.
"""

from functools import partial

from bridgit.constraints import KeyCards, aces, high_card_points, pair_aces, pair_key_cards, shape
from bridgit.engine import partner_bids, shows
from bridgit.model import PASS, SUITS, Bid, Strain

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
            forcing(ask, partial(_key_card_answers, major), trump=major, convention="RKCB"),
            shows(ask, together(ps, ASK), support),
        ]
    return [shows(Bid(6, major), together(ps, SLAM), support)]


def _key_card_answers(trumps, ps):
    answers = [Bid(5, suit) for suit in SUITS]
    clubs, diamonds, hearts, spades = answers
    return [
        *(partner_bids(bid, partial(_after_key_cards, trumps)) for bid in answers),
        shows(clubs, KeyCards(trumps, None, 0, 3)),
        shows(diamonds, KeyCards(trumps, None, 1, 4)),
        shows(hearts, KeyCards(trumps, False, 2, 5)),
        shows(spades, KeyCards(trumps, True, 2, 5)),
    ]


def _after_key_cards(trumps, ps):
    """A small slam needs four key cards and the queen, or all five. After 5C and 5D the queen
    can be missing without the asker knowing it."""
    five, six, seven = (Bid(level, trumps) for level in (5, 6, 7))
    queen = []
    if not ps.partner.public_summary.suits[trumps].have_queen:
        queen = [KeyCards(trumps, True, *range(6))]
    return [
        *to_play(five, six, seven),
        shows(seven, together(ps, GRAND_SLAM), pair_key_cards(trumps, None, 5), *queen),
        shows(six, pair_key_cards(trumps, True, 4, 5)),
        shows(six, pair_key_cards(trumps, None, 5)),
        *_stop(ps, five, six),
    ]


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
