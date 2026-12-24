"""The library's entry points."""

from bridgit.engine import BiddingState
from bridgit.model import AuctionError, Game
from bridgit.systems.two_over_one import SYSTEM

# The values of a game's BidSystem tags that mean the 2/1 system.
_SYSTEM_NAMES = (None, "", "LC-Basic")


def bidding_state(game, log_rules=False, system=SYSTEM):
    """The auction of the game, ready for the next call."""
    for name in (game.bid_system_ns, game.bid_system_ew):
        if name not in _SYSTEM_NAMES:
            raise ValueError(f"Unknown bidding system {name}.")
    return BiddingState(game, system, log_rules)


def suggest_call(game):
    """The CallDetails the system would choose for the next hand."""
    state = bidding_state(game)
    ps = state.next_to_act
    if not ps.has_hand:
        raise AuctionError(f"Can not suggest a call: {ps.direction} has no defined hand.")
    choices = state.choices()
    return choices.best_call or choices.pass_call()


def suggest_bid(deal, vulnerable, auction=""):
    """As BridgeBidder.SuggestBid: PBN strings in, the call out."""
    game = Game.from_deal(deal, vulnerable)
    game.auction.parse(auction)
    return str(suggest_call(game).call)


def bid_calls(game, system=SYSTEM):
    """Bids the game to the end, yielding the CallDetails of each call before it
    is made. Its descriptions depend on the auction, so read them at once."""
    state = bidding_state(game, system=system)
    while not state.contract.auction_complete:
        choices = state.choices()
        details = choices.best_call or choices.pass_call()
        yield details
        state.make_choice(details)


def bid_deal(game):
    """Bids the game to the end. The CallDetails of every call."""
    return list(bid_calls(game))
