# Bidding rules in YAML

Status (December 2026): a working pilot for the 1NT opening, and for Blackwood after 1H-3H
and 1S-3S. The normal app still uses the Python rules in `systems/two_over_one/`. The main
problem is repeated rules, see [Duplication](#duplication).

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
| `Parent` | Id of partner's bid that this answers, or the name of a shared table. Empty for an opening |
| `Priority` | Compared among all records with the same parent, whatever their bid. Lowest wins, ties are an error. Leave gaps (10, 20, 30) |
| `Condition` | See below. Empty fits every hand |
| `Bid` | `2C`, `3NT`, `Pass`, or `6 trumps` for the agreed suit |
| `Convention`, `Announce`, `Forcing` | Optional. One record per Id is enough. `Forcing` can only be `1 round` |
| `Trump` | Optional: this bid agrees a suit, such as `hearts`. From here on it is called trumps |
| `Answers` | Optional: partner answers from this table instead of from records with this Id as `Parent` |

### Shared tables

A table is the records that have its name as `Parent`:

```yaml
- Id: 1H-3H-4NT
  Parent: 1H-3H
  Priority: 10
  Condition: pair trump points 32+
  Bid: 4NT
  Answers: blackwood

- Id: blackwood-5C
  Parent: blackwood
  Priority: 10
  Condition: key cards 1 or 4
  Bid: 5C
  Answers: blackwood result
```

`Answers` can also name an Id, to reuse the answers to another bid.

### Conditions

| Notation | Meaning |
|---|---|
| `hcp 15-17` | High card points |
| `points 8+` | High cards plus length |
| `dummy points 8-9` | Points in support of the suit being bid |
| `hearts 4`, `spades 0-3`, `clubs 5+` | Suit length: exact, range, minimum |
| `hearts >= spades`, `spades > hearts` | Compares length |
| `pair hearts 8+` | Cards in both hands together, from what partner has shown |
| `pair points 25-31` | Points of both hands, counted for the suit being bid |
| `kings 0 or 4`, `pair kings 4` | Kings, in one hand or both |
| `balanced`, `flat`, `not balanced`, `not flat` | Flat is 4-3-3-3 |

With an agreed suit also:

| Notation | Meaning |
|---|---|
| `trumps 4+`, `pair trumps 9+` | Length of the agreed suit |
| `pair trump points 32+` | Points of both hands, counted for the agreed suit |
| `key cards 2 or 5 with queen`, `without queen` | Aces and the king of trumps; the queen of trumps |
| `pair key cards 0-3` | The same for both hands |
| `contract in trumps`, `not a jump` | About the auction, not the hand |

Terms are joined with `&`.

## Decisions

- **Records with the same parent and bid share an Id.** Stayman's 2C has five hand types,
  but partner sees only "2C", so all five must lead to the same answers. They stay
  separate records, each with its own priority, instead of one complex condition.
- **There is no "or"**, except for counts such as `key cards 1 or 4`. Write another
  record. This keeps conditions and priorities simple.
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
| `openings.yaml` | The 1NT, 1H and 1S openings |
| `1NT.yaml` | Natural replies and Stayman, to the end of the auction |
| `majors.yaml` | 1H-3H and 1S-3S, then 4NT or game |
| `slam.yaml` | Blackwood, as shared tables |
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

Blackwood was compared on deals where Python bids 1H-3H or 1S-3S, and with the auction forced
to 4NT on random hands, which reaches every record. Nothing differed in 4,610 and 18,000
deals. With a minor agreed the calls were the same too.

### Not covered

- Transfers and Gerber. Most hands that need them pass 1NT.
- Interference. The pilot stops bidding if the opponents do anything but pass.
- 1NT overcalls and balancing 1NT, which share the 1NT replies in the Python rules.
- Every other response to 1H and 1S: responder passes. The openings ignore seat and
  vulnerability, and 1H or 1S is also opened with hands that belong in 1C, 1D, 2C or 2NT.
- Every other opening, overcalls and general competitive bidding.

## Duplication

Decided: shared answer tables, built for Blackwood. The rest is a plan.

### How bad it is

Measured in December 2026 by letting the Python engine write its rules out as flat
records, one per hand type for every auction, with silent opponents. Rules that what was
already shown makes impossible are left out, and so are the 12 and 13-card suit rules.

| Opening | First 4 answers | Whole auction |
|---|---|---|
| 1NT | 212 | 2,400 |
| 1S | 920 | 25,000 |
| 1H | 1,574 | 41,000 |
| 1D | 2,464 | 71,000 |
| 1C | 3,433 | over 89,000, stopped early |
| 2C | 1,025 | not measured |

1. **General bidding and slam conventions** are about 86% of the records in the first four
   answers. In Python they are one list (`compete.py`), Blackwood and Gerber.
2. **Interference** can not be listed by auction. 8,000 random deals had 6,421 different
   contested auctions, 3,999 of them seen once.
3. **The 2C opening** has 642 records of its own, 172 when equal tables are shared.
4. **Openings** depend on seat and vulnerability: 825 records for the 16 combinations, 330 of
   them different.
5. **1H and 1S**: 14 of the 17 first responses are mirrors. Sharing them saves only about
   100 records.

Without general bidding and slams, the first four answers after all openings are about 1,340
records, or 715 with equal tables shared.

### What to do about it

| Step | Helps with | State |
|---|---|---|
| 1. Shared answer tables: `Answers: blackwood` | Slams, 2C, 1NT overcalls | Built |
| 2. Words for the agreed suit: `6 trumps`, `key cards 1 or 4` | Tables for any suit | Built |
| 3. A general table for when nothing specific applies. Some tables end with it and others must not, so each has to say so | General bidding, interference | |
| 4. More words about the auction: `partner's suit`, `cheapest raise`, `seat 3`, `not vulnerable` | Interference, openings | |
| 5. Named conditions, such as `opener accepts invite` | Reading; removes no records | Any time |
| 6. A suit variable, `1NT-2C-2M` | Majors | Only if the mirrors still bother |

The cost of shared tables is that an auction can not be read in one place. A command that
prints all the rules for a given auction would make up for that.

### What the Blackwood pilot showed

- 18 records serve every agreed suit. Written out they would be needed again after every
  auction that can ask for key cards.
- `Id` can stay parent + bid: a table's name takes the place of the parent, as in
  `blackwood-5C`.
- The suit is worked out when the files are loaded, by following every path from an opening.
  Using `trumps` where no suit is agreed is therefore an error at load time.
- **Not solved:** the record that bids 4NT is repeated in every table that may ask. A way to
  include a table in another one would fix this, and step 3 needs the same thing.

## Other open questions

- **Interference.** Records assume the opponents pass. An idea: an optional field such as
  `Over: 2C` for the opponent's call.
- **Missing conditions:** suit quality, stoppers, aces, seat, vulnerability, passed hand.
- **Slams after a 1NT opening.** The Python rules try Gerber before the natural 4NT and
  6NT replies. In 3,000 deals with 16+ points opposite a 1NT opening, those two were never
  bid (they do occur elsewhere). Decide what is wanted when adding Gerber.

## Next steps

1. Add a way to include a table in another one, and try it with the 4NT record and the
   general table (`compete.py`) after 1H-3H-4H.
2. Add transfers to `1NT.yaml` and widen `_in_scope` in the test. This completes the usual
   1NT replies.
3. Add Gerber as a shared table, then interference and the 1NT overcall.
4. Convert the suit openings, then overcalls and competitive bidding.
5. Write a second system. A candidate is the No Fear Bridge "American style" cheat sheet
   (`bridge_american.md`, not in the repository). Its text conversion lost suit symbols and
   separated point ranges from their bids, so it has to be translated by hand and reviewed.

For each step, compare with the Python rules as the pilot test does. Some Python rules never
fire in the reference deals (`unverified_rules.txt`), so check those by reading.
