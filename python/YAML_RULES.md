# Bidding rules in YAML

Status (December 2026): a working pilot for the 1NT opening. The normal app still
uses the Python rules in `systems/two_over_one/`. Open question: how to avoid
repeated rules, see [Duplication](#duplication-undecided).

## Goal

Keep a bidding system in data files that can be read and edited without knowing the
code, so that other systems than 2/1 can be added. `PLAN.md` chose Python objects over
YAML; that was for matching C# first, which is done.

## How bidding works

1. **Candidates:** the rules whose `Parent` is partner's last bid. For an opening,
   the rules with an empty `Parent`.
2. **Match:** those whose `Condition` fits my hand.
3. **Choose:** the lowest `Priority` wins.

The hand makes the choice; `Parent` only limits which rules are considered. If nothing
fits, the call is Pass.

A condition is used twice: to choose the bid, and to work out what the bid tells
partner. That is why conditions are simple ranges.

## Format

```yaml
- Id: 1NT-2C
  Parent: 1NT
  Priority: 10
  Condition: points 8+ & hearts 4 & spades 0-4 & not flat
  Bid: 2C
  Convention: Stayman
  Forcing: 1 round
```

| Field | Meaning |
|---|---|
| `Id` | Parent's Id + `-` + bid; just the bid for an opening. Used for chaining |
| `Parent` | Id of partner's bid that this answers. Empty for an opening |
| `Priority` | Compared among all records with the same parent, whatever their bid. Lowest wins, ties are an error. Leave gaps (10, 20, 30) |
| `Condition` | See below. Empty fits every hand |
| `Bid` | `2C`, `3NT`, `Pass` |
| `Convention`, `Announce`, `Forcing` | Optional. One record per Id is enough. `Forcing` can only be `1 round` |

### Conditions

| Notation | Meaning |
|---|---|
| `hcp 15-17` | High card points |
| `points 8+` | High cards plus length |
| `dummy points 8-9` | Points in support of the suit being bid |
| `hearts 4`, `spades 0-3`, `clubs 5+` | Suit length: exact, range, minimum |
| `hearts >= spades`, `spades > hearts` | Compares length |
| `pair hearts 8+` | Cards in both hands together, from what partner has shown |
| `balanced`, `flat`, `not balanced`, `not flat` | Flat is 4-3-3-3 |

Terms are joined with `&`.

## Decisions

- **Records with the same parent and bid share an Id.** Stayman's 2C has five hand types,
  but partner sees only "2C", so all five must lead to the same answers. They stay
  separate records, each with its own priority, instead of one complex condition.
- **There is no "or".** Write another record. This keeps conditions and priorities simple.
- **No `Level` field.** It follows from `Parent`.
- **Numbers are written directly in the rules.** Named ranges on the 1NT record
  (`weak: 0-7`) were confusing: they described the responder's hand, not the opener's.
- **One file per opening**, holding everything after it. All opening bids go together in
  `openings.yaml`, because they compete with each other.
- **No loops or logic in YAML.** The few cases that need them should call named Python
  functions.

## The pilot

In `src/bridgit/systems/yaml_pilot/`:

| File | Contents |
|---|---|
| `openings.yaml` | The 1NT opening |
| `1NT.yaml` | Natural replies and Stayman, to the end of the auction |
| `conditions.py` | Turns the condition notation into the existing constraint objects |
| `rule_book.py` | Loads and checks records; builds the engine's normal rule objects |

The engine itself did not change. `api.py` and the `bid` command only got a way to choose
the system. PyYAML is an optional extra; the Python rules do not need it.

    pip install '.[yaml]'
    python -m bridgit bid --rules yaml --deal "N:KQ4.A53.KQ72.K85 JT9.QT8.AJT.J942 A832.KJ94.64.Q73 765.762.9853.AT6"

### Checked against the Python rules

`tests/unit/test_yaml_pilot.py` bids 3,000 random deals with both and compares the calls,
the notes and what each call shows. A one-time run of 20,000 deals differed in 10 auctions,
of two kinds, listed in the test as `_PYTHON_GOES_ON`: Python's general competitive rules
bid on over a finished game, and the pilot has no such rules.

The comparison only uses 1NT openings, silent opponents, and responders with at most
15 points who would not transfer.

### Not covered

- Transfers and Gerber. Most hands that need them pass 1NT.
- Interference. The pilot stops bidding if the opponents do anything but pass.
- 1NT overcalls and balancing 1NT, which share the 1NT replies in the Python rules.
- Every other opening, overcalls and general competitive bidding.

## Duplication (undecided)

Seen in `1NT.yaml`, 68 records:

1. **Repeated conditions.** `hcp 16-17 & points 16-18` (opener accepts an invitation) and
   `hcp 15 & points 15-16` (declines) appear 13 and 11 times.
2. **Mirrored suits.** The branches after 2H and 2S are nearly the same. 1H and 1S openings
   would be too. They are not exact mirrors: after 2H opener can also have 4 spades, so
   `1NT-2C-2H-2NT` and `1NT-2C-2H-3NT` have extra answers.
3. **Same replies, different start.** 1NT overcalls use mostly the replies to a 1NT opening;
   balancing 1NT uses them with other point ranges.
4. **Conventions reachable from many places.** Blackwood and Gerber, and also the end of
   Gerber: each of its four answers leads to the same three final bids.

Options. These are ideas, none is built:

| Option | Helps with | Cost |
|---|---|---|
| Accept it, and rely on checks and tests | – | Edits must be made in several places |
| Named conditions, such as `accept invite` | 1 | A reader must look the name up. Name whose hand it describes |
| Several parents: `Parent: [1NT-2C-2H, 1NT-2C-2S]` | 4, parts of 2 | `Id` can no longer be parent + bid |
| A suit variable: `1NT-2C-2M`, with M = hearts or spades | 2 | Exceptions need their own records; harder to read |
| `Replies as: 1NT` on another bid | 3, 4 | Different point ranges still need a solution |

Named conditions are the smallest step and do not affect the tree. The other options change
how records are chained, so try them on real cases first: transfers for mirrored suits,
the 1NT overcall for shared replies.

## Other open questions

- **Interference.** Records assume the opponents pass. An idea: an optional field such as
  `Over: 2C` for the opponent's call.
- **Fallback.** Competitive bidding can not be listed auction by auction. It needs rules
  used when no other record applies, as `compete.py` has now.
- **Bids that depend on the auction**, such as "5 of the agreed suit" after Blackwood or
  "the cheapest raise" over an overcall.
- **Missing conditions:** suit quality, stoppers, points of the pair, aces and key cards,
  seat, vulnerability, passed hand.
- **Slams after a 1NT opening.** The Python rules try Gerber before the natural 4NT and
  6NT replies. In 3,000 deals with 16+ points opposite a 1NT opening, those two were never
  bid (they do occur elsewhere). Decide what is wanted when adding Gerber.

## Next steps

1. Decide on duplication, at least for repeated conditions.
2. Add transfers to `1NT.yaml` and widen `_in_scope` in the test. This completes the usual
   1NT replies and tests the choice on mirrored suits.
3. Add Gerber, interference and the 1NT overcall.
4. Convert the suit openings, then overcalls and competitive bidding.
5. Write a second system. A candidate is the No Fear Bridge "American style" cheat sheet
   (`bridge_american.md`, not in the repository). Its text conversion lost suit symbols and
   separated point ranges from their bids, so it has to be translated by hand and reviewed.

For each step, compare with the Python rules as the pilot test does. Some Python rules never
fire in the reference deals (`unverified_rules.txt`), so check those by reading.
