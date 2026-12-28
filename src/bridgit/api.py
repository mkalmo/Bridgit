"""The library's entry points."""

from bridgit.engine import BiddingState
from bridgit.model import AuctionError, Game
from bridgit.systems import DEFAULT, load_system


def _system_of(game):
    """The system that the game's BidSystem tags name. A side without one plays 2/1."""
    ns, ew = (name or DEFAULT for name in (game.bid_system_ns, game.bid_system_ew))
    system = load_system(ns)
    if load_system(ew) is not system:
        raise ValueError(f"Both sides must play the same system, not {ns} and {ew}.")
    return system


def bidding_state(game, log_rules=False, system=None):
    """The auction of the game, ready for the next call.

    `system` is a system object, used instead of the one the game names.
    """
    return BiddingState(game, system or _system_of(game), log_rules)


def suggest_call(game):
    """The CallDetails the system would choose for the next hand."""
    state = bidding_state(game)
    ps = state.next_to_act
    if not ps.has_hand:
        raise AuctionError(f"Can not suggest a call: {ps.direction} has no defined hand.")
    choices = state.choices()
    return choices.best_call or choices.pass_call()


def suggest_bid(deal, vulnerable, auction="", system=None):
    """As BridgeBidder.SuggestBid: PBN strings and the system's name in, the call out."""
    game = Game.from_deal(deal, vulnerable)
    game.bid_system_ns = game.bid_system_ew = system
    game.auction.parse(auction)
    return str(suggest_call(game).call)


def bid_calls(game):
    """Bids the game to the end, yielding the CallDetails of each call before it
    is made. Its descriptions depend on the auction, so read them at once."""
    state = bidding_state(game)
    while not state.contract.auction_complete:
        choices = state.choices()
        details = choices.best_call or choices.pass_call()
        yield details
        state.make_choice(details)


def bid_deal(game):
    """Bids the game to the end. The CallDetails of every call."""
    return list(bid_calls(game))
