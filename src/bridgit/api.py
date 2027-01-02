"""The library's entry points."""

from bridgit.engine import BiddingState
from bridgit.model import PASS, AuctionError, Game, parse_call
from bridgit.notes import call_notes
from bridgit.systems import DEFAULT, load_system


def _system_of(game):
    """The system that the game's BidSystem tags name. A side without one plays DEFAULT."""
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


def full_auction(deal, vulnerable="None", system=None):
    """The whole auction of a deal, as the list that bidding_turn has under "auction".
    See api.md."""
    game = Game.from_deal(deal, vulnerable)
    game.bid_system_ns = game.bid_system_ew = system
    return [_made_call(details) for details in bid_calls(game)]


def _made_call(details):
    return {
        "seat": str(details.position.direction),
        "call": str(details.call),
        "notes": call_notes(details),
    }


def bidding_turn(deal, vulnerable="None", auction=(), system=None):
    """One turn of an auction for a practice app, as a dict ready for JSON. See api.md.

    `auction` is a list of calls such as "1NT", starting with the dealer.
    """
    game = Game.from_deal(deal, vulnerable)
    game.bid_system_ns = game.bid_system_ew = system
    state = bidding_state(game)
    made = []
    for text in auction:
        call = parse_call(text)
        choices = state.choices()
        made.append({
            "seat": str(state.next_to_act.direction),
            "call": str(call),
            "notes": call_notes(choices[call]) if call in choices else [],
        })
        state.make_call(call)

    result = {"auction": made, "turn": None, "finished": True, "options": [], "recommended": None}
    if state.contract.auction_complete:
        return result
    ps = state.next_to_act
    choices = state.choices()
    best = choices.best_call
    # Pass is always an option. If it came only when no rule fits, it would give the hand away.
    if PASS not in choices:
        choices.pass_call()
    if ps.has_hand:
        result["recommended"] = str(best.call if best else PASS)
    result["turn"] = str(ps.direction)
    result["finished"] = False
    result["options"] = [
        {"call": str(call), "notes": call_notes(choices[call])} for call in sorted(choices)
    ]
    return result
