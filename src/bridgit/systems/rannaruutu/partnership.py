"""What this hand needs, given what partner has shown so far, and answers that many rule
lists share."""

from bridgit.constraints import high_card_points, shape
from bridgit.engine import partner_bids, properties, shows
from bridgit.model import PASS


def together(ps, range_, own=0):
    """The points this hand needs for the pair to have at least `range_`, and `own` or more."""
    partners = (ps.partner.public_summary.high_card_points or (0, 40))[0]
    low, high = range_
    return high_card_points(max(low - partners, own), high - partners)


def fit(ps, suit):
    """The cards this hand needs for an eight-card fit."""
    return shape(suit, max(8 - ps.partner.public_summary.suits[suit].get_shape()[0], 0), 13)


def accepts(bid, low):
    """Partner's rules after an invitation: `bid` with `low` or more points, or else pass."""
    return lambda ps: [shows(bid, high_card_points(low, 40)), shows(PASS)]


def to_play(*bids):
    """Partner passes these."""
    return [partner_bids(bid, lambda ps: [shows(PASS)]) for bid in bids]


def forcing(bid, factory, to_game=False, **others):
    """Like partner_bids, for a bid that is forcing for one round or to game. The factory's
    rules must then have a bid for every hand."""
    return properties(bid, partner_bids(factory).partner_bids, forcing_1_round=True,
                      forcing_to_game=to_game, **others)
