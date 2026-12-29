"""Natural bidding in a game-forcing auction, for either partner and any round.

A fit or no-trump is bid to game at once with a minimum, and slowly with three or more points
extra. Once a major is agreed new suits are cue bids. A slam in a major is bid with the key card ask, others on points. No bid here is above 3NT unless it is game, so 3NT is always
there for a hand with nothing else to say.
"""

from bridgit.constraints import NOT_BALANCED, OPPS_STOPPED, high_card_points, shape
from bridgit.engine import partner_bids, shows
from bridgit.model import PASS, SUITS, Bid, Strain

from .cue_bids import interest, slam_tries
from .fallback import MAJORS, MINORS, SLAM, in_game
from .partnership import accepts, fit, forcing, together
from .slam import key_card_suit, major_slam

NT = Strain.NOTRUMP

EXTRA = 3
NEGATIVE = 7
SLAM_INVITE = 31


def game_force(ps):
    if in_game(ps):
        return _above_game(ps)
    major = _agreed_major(ps)
    low, high = _points(ps)
    if major is not None and high > NEGATIVE:
        return [
            partner_bids(game_force),
            *slam_tries(ps, major, interest(ps, low + EXTRA)),
            shows(Bid(4, major)),
        ]
    return [
        partner_bids(game_force),
        *(forcing(Bid(level, strain), game_force, to_game=True)
          for level in (1, 2, 3) for strain in (*SUITS, NT)
          if (level, strain) != (3, NT)),
        *major_fits(ps),
        *new_suits(ps),
        *_notrump_or_ask(ps),
    ]


def _agreed_major(ps):
    """The major that partner has just raised, or bid with a known fit."""
    bid = ps.partner.bid
    if bid is None or bid != ps.contract.bid or bid.suit not in MAJORS:
        return None
    known = _cards(ps, bid.suit)[0] + _cards(ps.partner, bid.suit)[0]
    return bid.suit if known >= 8 else None


def _cards(ps, suit):
    return ps.public_summary.suits[suit].get_shape()


def _points(ps):
    return ps.public_summary.high_card_points or (0, 40)


def cheapest(ps, strain):
    """The lowest legal bid in the strain below 3NT, or None."""
    for level in (1, 2, 3):
        bid = Bid(level, strain)
        if ps.is_valid_next_call(bid):
            return None if bid == Bid(3, NT) else bid
    return None


def _minimum_and_extra(ps):
    """What is a minimum and what is more, given what this hand has shown. The minimum is None
    for a negative hand, which has nothing to tell apart."""
    low, high = _points(ps)
    if high <= NEGATIVE:
        return None, high_card_points(0, 40)
    return high_card_points(low, low + EXTRA - 1), high_card_points(low + EXTRA, 40)


def _slam(ps, strain, *constraints):
    return shows(Bid(6, strain), together(ps, SLAM), *constraints)


def major_fits(ps, forced=True):
    """Raises, and long suits opposite known length. Without a game force by points alone."""
    rules = []
    for major in MAJORS:
        if _cards(ps.partner, major)[0] < 2:
            continue
        support = fit(ps, major)
        slow, game = cheapest(ps, major), Bid(4, major)
        if not forced:
            rules += [
                shows(game, together(ps, (24, 40)), support),
                shows(Bid(3, major), together(ps, (22, 23)), support),
            ]
            if ps.contract.bid.suit is not major or ps.contract.bid.level == 1:
                rules.append(shows(Bid(2, major), together(ps, (19, 21)), support))
            continue
        rules += major_slam(ps, major)
        minimum, extra = _minimum_and_extra(ps)
        if slow is None:
            rules.append(shows(game, support))
        else:
            rules.append(shows(slow, extra, support))
            if minimum is not None:
                rules.append(shows(game, minimum, support))
    return rules


def new_suits(ps):
    """Suits not shown yet, a sixth card, and a raise of partner's minor."""
    new, rebids = [], []
    for suit in reversed(SUITS):
        bid = cheapest(ps, suit)
        # Partner's own suit, or one where partner is short, is not worth showing.
        if bid is None or _cards(ps.partner, suit)[1] < 2:
            continue
        if ps.opps_pair_state.have_shown_suit(suit):
            continue
        shown = _cards(ps, suit)[0]
        if shown >= 4:
            if shown < 6:
                rebids.append(shows(bid, shape(6, 13)))
        elif not ps.pair_state.have_shown_suit(suit):
            new.append((suit, bid))
    rules = []
    for length in range(13, 4, -1):
        for suit, bid in new:
            unbalanced = [] if suit.is_major else [NOT_BALANCED]
            rules.append(shows(bid, shape(length), *unbalanced))
    # A negative hand waits with no-trump instead of showing four cards.
    fours = [] if _points(ps)[1] <= NEGATIVE else [
        (suit, bid) for suit, bid in reversed(new) if _cards(ps.partner, suit)[1] >= 4
    ]
    rules += [shows(bid, shape(4)) for suit, bid in fours if suit.is_major]
    rules += rebids
    for minor in MINORS:
        if _cards(ps.partner, minor)[0] >= 4 and (bid := cheapest(ps, minor)) is not None:
            rules.append(shows(bid, NOT_BALANCED, fit(ps, minor)))
    return rules + [
        shows(bid, NOT_BALANCED, shape(4)) for suit, bid in fours if not suit.is_major
    ]


def _notrump_or_ask(ps):
    """After the opponents came in, a hand without a stopper bids their suit."""
    rules = notrump(ps)
    theirs = [s for s in ps.opps_pair_state.shown_suits if not ps.pair_state.have_shown_suit(s)]
    ask = cheapest(ps, theirs[-1]) if theirs else None
    if ask is None:
        return rules
    return [*(shows(rule.call, *rule.constraints, OPPS_STOPPED) for rule in rules), shows(ask)]


def _slams_without_major(ps):
    rules = [
        _slam(ps, minor, NOT_BALANCED, fit(ps, minor))
        for minor in MINORS if _cards(ps.partner, minor)[0] >= 4
    ]
    return [*rules, _slam(ps, NT)]


def slam_invite(ps):
    """4NT, if partner has limited the hand and can have enough for a slam, and it does not ask
    for key cards."""
    low, high = _points(ps.partner)
    least, most = max(SLAM_INVITE - low, SLAM[0] - high), SLAM[0] - 1 - low
    if high == 40 or least > most or key_card_suit(ps) is not None:
        return []
    return [shows(Bid(4, NT), high_card_points(least, most))]


def notrump(ps):
    """There is a bid here for every hand."""
    rules = [*_slams_without_major(ps), *slam_invite(ps)]
    minimum, extra = _minimum_and_extra(ps)
    slow, two, three = cheapest(ps, NT), Bid(2, NT), Bid(3, NT)
    if slow is None:
        return [*rules, shows(three)]
    if minimum is None:
        return [*rules, shows(slow)]
    return [
        *rules,
        shows(two, extra),
        shows(three if slow == two else slow, minimum),
    ]


def choose_notrump(ps, invite, game, accept):
    """2NT and 3NT by a hand that has no fit, without a game force. Opener goes on over 2NT
    with `accept` points. Without `invite` there is no 2NT."""
    two, three, four = (Bid(level, NT) for level in (2, 3, 4))
    rules = [shows(three, game)]
    if slam := slam_invite(ps):
        rules = [partner_bids(four, game_force), *slam, *rules]
    if invite is not None:
        rules += [partner_bids(two, accepts(three, accept)), shows(two, invite)]
    return rules


def _above_game(ps):
    if ps.contract.bid.level >= 6:
        return [shows(PASS)]
    rules = [partner_bids(game_force)]
    for major in MAJORS:
        if _cards(ps.partner, major)[0] >= 2:
            rules += major_slam(ps, major)
    rules += _slams_without_major(ps)
    if ps.contract.bid == Bid(3, NT):
        for major in MAJORS:
            if _cards(ps.partner, major)[0] >= 2:
                rules.append(shows(Bid(4, major), fit(ps, major)))
            if _cards(ps, major)[0] < 6 and _cards(ps.partner, major)[1] >= 2:
                rules.append(shows(Bid(4, major), shape(6, 13)))
        rules += slam_invite(ps)
    return [*rules, shows(PASS)]
