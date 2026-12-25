"""Records what the Python bidder does with a deal, in the form of the reference
tool (tools/reference/Program.cs), so the two can be compared. Rules that Python
has corrected are replaced by those of C#, see csharp_rules.py."""

from bridgit.api import bidding_state
from bridgit.model import Direction, Game, parse_call

from csharp_rules import csharp_rules


@csharp_rules()
def trace(record, steps):
    """The first `steps` steps for a reference record's deal and auction."""
    game = Game.from_deal(record["deal"], record["vulnerable"])
    state = bidding_state(game, log_rules=True)
    given = record["auction"].split() if "auction" in record else None
    result = []
    for i in range(steps):
        forced = parse_call(given[i]) if given is not None and i < len(given) else None
        make = given is None or i < len(given)
        result.append(_step(state, forced, make))
    return result


def _step(state, forced, make):
    ps = state.next_to_act
    choices = state.choices()
    step = {"seat": str(ps.direction), "table": choices.table}
    step["rules"] = [_rule(*entry) for entry in choices.log]

    suggested = None
    if ps.has_hand:
        suggested = choices.best_call
        if suggested is None:
            step["fallback"] = True
            suggested = choices.pass_call()
        step["suggested"] = str(suggested.call)

    made = suggested if forced is None else None
    call = suggested.call if forced is None else forced
    step["call"] = str(call) if make else None

    shown = made or (choices[call] if call in choices else None)
    if shown is not None:
        step["annotations"] = [str(a) for a in shown.annotations]
        step["descriptions"] = [", ".join(d) for d in shown.descriptions()]

    if not make:
        return step
    if made is not None:
        state.make_choice(made)
    else:
        state.make_call(call)

    step["public"] = {str(d): state.positions[d].public_summary.to_dict() for d in Direction}
    step["pairs"] = {
        name: _pair(state.positions[d].pair_state)
        for name, d in (("NS", Direction.N), ("EW", Direction.E))
    }
    return step


def _rule(rule, outcome, failing):
    result = {"call": str(rule.call), "outcome": outcome.value}
    if failing:
        result["failing"] = [type(c).__name__ for c in failing]
    return result


def _pair(pair):
    forced = pair.forced_position
    trump, last = pair.trump_suit, pair.last_shown_suit
    return {
        "forced_to_game": pair.forced_to_game,
        "trump": None if trump is None else trump.name.title(),
        "shown": {
            s.name.title(): str(pair.first_to_show(s).direction) for s in sorted(pair.shown_suits)
        },
        "last_shown": None if last is None else last.name.title(),
        "forced": None if forced is None else [str(forced.direction), pair.forced_through_round],
    }


def first_difference(record, steps):
    """A short account of where Python and C# part, or None.

    A YAML table leaves out rules that can never apply and does not follow the order
    of C#, so there the rules considered are not compared, only their effect.
    """
    for i, (mine, theirs) in enumerate(zip(trace(record, steps), record["steps"])):
        if mine.pop("table") is not None:
            mine, theirs = (
                {k: v for k, v in step.items() if k not in ("rules", "fallback")}
                for step in (mine, theirs)
            )
        for key in [*theirs, *(k for k in mine if k not in theirs)]:
            a, b = mine.get(key), theirs.get(key)
            if a == b:
                continue
            if key == "rules":
                n = next((n for n, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                a, b = a[n : n + 1], b[n : n + 1]
                key = f"rules[{n}]"
            return f"{record['id']} step {i} {key}: python {a} != C# {b}"
    return None
