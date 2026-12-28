# Bidding rules in YAML

Status (December 2026): the normal system uses YAML tables for the answers to 1NT and 2NT
bids and for responder's first bid after an overcall, and Python rules for the rest. The two work together, so more tables can follow one
at a time, each replacing its Python rules. A separate pilot has tables that are not used yet.

## Goal

Have few rules in code, and the rest in data files that can be read and edited without
knowing the code, so that other systems than 2/1 can be added. Not everything has to be
YAML: some auctions can stay in Python, where YAML would be longer or harder to read.

## How bidding works

1. **Candidates:** the rules whose `Parent` is partner's last bid. For an opening,
   the rules with an empty `Parent`.
2. **Match:** those whose `Condition` fits my hand.
3. **Choose:** the lowest `Priority` wins.

The hand makes the choice; `Parent` only limits which rules are considered. If nothing
fits, the call is Pass. After a bid with no answers of its own the system's default is used:
`compete.py`, or the table `general` in the pilot.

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
| `Bid` | `2C`, `3NT`, `Pass`, or `6 trumps` for the agreed suit. `2C or X` is a double when the opponent has just bid 2C |
| `Convention`, `Announce`, `Forcing` | Optional. One record per Id is enough. `Forcing` is `1 round` or `1 round unless passed hand` |
| `Trump` | Optional: this bid agrees a suit, such as `hearts` or `partner's suit`. From here on it is called trumps |
| `Answers` | Optional: partner answers from this table instead of from records with this Id as `Parent` |
| `Overcalled` | Optional: the table used instead when the next opponent bids another suit. `same answers` when a bid should change nothing |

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

One table can hold the records of another. They take the place given by `Priority`:

```yaml
- Parent: 1H-3H
  Priority: 10
  Include: slam try
```

A bid that is in both can be made for either reason. Partner can not tell which, so the
answers must be the same; otherwise loading fails. The exception is `partner bid 1NT or 2NT`
against `partner did not bid 1NT or 2NT`: 4C is Gerber in one case and natural in the other.

`If: trumps agreed` on an `Include` leaves the records out when no suit is agreed.

### Together with Python

```yaml
- Parent: 1NT
  Priority: 52
  Include: python transfers
```

This puts a rule list from Python in its place among the records. `Answers: python 1NT replies`
lets Python choose partner's answers. The names are listed where the tables are loaded, in
`two_over_one/tables/__init__.py`. In the other direction Python calls `TABLES.answers`,
or `TABLES.over_overcall` for a table that depends on the overcall.
Once an included list has used a call, later records can not use it.

### Names for point ranges

The same table serves a 1NT opening, overcall and balancing bid, which have different ranges:

```yaml
- Names: 1NT opening
  For: 1NT
  Words:
    weak: points 0-7
    invite: points 8-9
```

A condition can then say `invite & hearts 4`. The names also hold in everything after the table.

### When the opponents bid

- A table named by `Answers` still applies; bids that are no longer possible drop out.
- Records written for one auction assumed silent opponents. Partner uses the table `general`
  instead (in the normal system `compete.py`), or the one named by `Overcalled`.
- A double takes no room and changes nothing.

Two table names are special. `general` is also used when partner's last call was a pass.
`overcall` is for the first turn of a side whose opponents opened.

### Bids that depend on the overcall

In a table named by `Overcalled`, a bid can be described instead of named:

```yaml
- Id: responder overcalled-cue bid
  Parent: responder overcalled
  Priority: 140
  Condition: partner bid 1H or 1S & pair partner's suit 8+ & support points 11+
  Bid: cue bid
  Trump: partner's suit
  Forcing: 1 round
  Answers: python answers to a major raise
```

| Bid | Meaning | After 1H-(2C) |
|---|---|---|
| `raise` | The cheapest bid in partner's suit | 2H |
| `jump raise` | One level higher | 3H |
| `cue bid` | The cheapest bid in their suit | 3C |
| `jump in their suit` | One level higher | 4C |
| `lower new suit`, `higher new suit` | The cheapest bid in one of the two unbid suits | 2D, 2S |
| `jump in lower new suit`, `jump in higher new suit` | One level higher | 3D, 3S |

None of them goes above the 5 level. An overcall of 1NT, or in partner's own suit, leads to
the default of the system.

### Conditions

| Notation | Meaning |
|---|---|
| `hcp 15-17` | High card points |
| `points 8+` | High cards plus length |
| `dummy points 8-9` | Points in support of the suit being bid |
| `hearts 4`, `spades 0-3`, `clubs 5+` | Suit length: exact, range, minimum |
| `hearts >= spades`, `spades > hearts` | Compares length |
| `hearts better than spades`, `better than or equal to` | Longer, or as long and stronger |
| `longest suit clubs` | Longer than every other suit |
| `pair hearts 8+`, `pair hearts 0-7` | Cards in both hands together, from what partner has shown |
| `pair points 25-31` | Points of both hands, counted for the suit being bid |
| `aces 1`, `kings 0 or 4`, `pair aces 3-4` | Aces and kings, in one hand or both |
| `decent spades`, `good spades`, `excellent spades` | Quality of the suit, at least |
| `opponents stopped` | Every suit the opponents have shown |
| `balanced`, `flat`, `not balanced`, `not flat` | Flat is 4-3-3-3 |

About the auction, not the hand:

| Notation | Meaning |
|---|---|
| `not a jump`, `single jump`, `jump of 1 or 2` | How many levels the bid skips |
| `level 2-3`, `level 2+` | The level of the bid itself |
| `not their suit` | The opponents have not shown the suit being bid |
| `opponents hold the contract`, `forced to bid` | |
| `partner bid 1NT or 2NT`, `partner did not bid 1NT or 2NT` | Partner's last call |

In a table named by `Overcalled` also:

| Notation | Meaning |
|---|---|
| `partner's suit`, `their suit`, `lower new suit`, `higher new suit` | Used like `hearts`: `pair partner's suit 8+`, `lower new suit 4` |
| `support points 11+` | Dummy points in partner's suit, when bidding something else |
| `partner bid 1C or 1D`, `they bid 1H`, `they did not bid 1H` | The record is only for these bids |

With an agreed suit also:

| Notation | Meaning |
|---|---|
| `trumps 4+`, `pair trumps 9+` | Length of the agreed suit |
| `pair trump points 32+` | Points of both hands, counted for the agreed suit |
| `key cards 2 or 5 with queen`, `without queen` | Aces and the king of trumps; the queen of trumps |
| `pair key cards 0-3` | The same for both hands |
| `contract in trumps` | About the auction, not the hand |

Terms are joined with `&`.

## Decisions

- **Records with the same parent and bid share an Id.** Stayman's 2C has five hand types,
  but partner sees only "2C", so all five must lead to the same answers. They stay
  separate records, each with its own priority, instead of one complex condition.
- **There is no "or"**, except for counts such as `key cards 1 or 4`. Write another
  record. This keeps conditions and priorities simple.
- **No `Level` field.** It follows from `Parent`.
- **Numbers are written directly in the rules**, unless one table serves several ranges. The
  names then belong to the table and not to the 1NT record, where `weak: 0-7` was confusing: it
  described the responder's hand, not the opener's.
- **One file per opening**, holding everything after it. All opening bids go together in
  `openings.yaml`, because they compete with each other.
- **No loops or logic in YAML.** The few cases that need them should call named Python
  functions.

## Where things are

| Folder in `src/bridgit/systems/` | Contents |
|---|---|
| `two_over_one/` | The normal system: Python rules |
| `two_over_one/tables/` | Its YAML tables: `1NT.yaml`, `2NT.yaml`, `responder_overcalled.yaml` |
| `yaml_rules/` | The loader. `rule_book.py`: records; `conditions.py`: conditions; `overcall.py`: words that depend on the overcall |
| `yaml_pilot/` | Tables that the normal system does not use yet |

The pilot is a bidding system of its own, with the 1NT answers and
`responder_overcalled.yaml` of the normal one:

    python -m bridgit bid --system yaml-pilot --deal "N:KQ4.A53.KQ72.K85 JT9.QT8.AJT.J942 A832.KJ94.64.Q73 765.762.9853.AT6"

| File | Contents |
|---|---|
| `openings.yaml` | The 1NT and one of a suit openings, 1st seat rules |
| `minors.yaml` | 1C-2C, 1C-3C, 1D-2D and 1D-3D |
| `majors.yaml` | 1H-3H and 1S-3S, then slam, game or pass |
| `overcalls.yaml` | Suit overcalls over a suit opening |
| `general.yaml` | Shared table: general bidding (`compete.py`) |
| `slam.yaml` | Shared tables: Blackwood and Gerber |

### The 1NT and 2NT tables

They replaced `stayman.py` and half of `notrump.py`. Transfers and Gerber are still Python.
All 24,000 reference deals and the PBN deals still match C#, and 12,480 forced auctions
matched the Python rules they replaced. `tests/unit/test_tables.py` keeps a selection of
those: two for each record and each name, that change when it is broken. The exceptions are
ranges that nothing can reach: `40` for balancing, and `small slam` after an overcall, where
Gerber comes first.

One correction: after 1NT-2C-2D a hand with 17+ points and no 5-card major bids 4C, Gerber.
C# passes 2D, because its Gerber only applies when partner's last bid was no-trump.

Rules of C# that can never apply are left out, such as a natural 2C over 1NT, which Stayman has
taken. So for all tables the comparison with C# skips the list of rules considered, and still
compares the calls, notes, descriptions and everything shown.

### Responder after an overcall

`responder_overcalled.yaml` replaced `_opps_overcalled_suit` and `initiate_negative`. Python still
answers: `rebids.py`, or `compete.py` for a bid without `Answers`. All reference deals still match
C#, and 12,000 forced auctions matched the Python rules, over every suit overcall up to the 5 level
and with a passed hand too. `tests/unit/test_tables.py` keeps 60 of those, two for each term of each
condition; only `they bid 1D` with a 1H bid can not matter. The choices were also compared without a hand, for every opening and overcall:

- After 1C-(2C) and the like general bidding is used. Python had one bid, 3C, as both the raise and
  the cue bid, and did not consider hearts. No reference deal has such an overcall.
- Python failed with an error after some overcalls at the 6 and 7 level.
- With 6-6 in their suit and a higher one, and at most 5 points, the jump is not in their suit.

Kept as they were, though they look wrong: 1S over a 1H overcall is not forcing, while 1H and 1S
over 1D are; and 3D after 1C-(1D) is a weak jump in the opponents' suit.

### Checked against the Python rules

This is about the pilot, in `tests/unit/test_yaml_pilot.py`.

The suit openings, the raises and what follows them are compared in calls, notes and what
each call shows. Some tests
force the first calls on random hands, to reach records that natural auctions rarely use.
Breaking each record of the shared tables in turn showed that the deals notice all but five,
which no auction of the pilot can reach: `general-2C`, `forced-2C`, `forced-2D`, `forced-1NT`
and `overcall-2S`.

Overcalls were the same on 20,000 hands, except where Python doubles or bids 1NT. So were 250
natural deals with a raise and an overcall. Known differences:

- Without an agreed suit there is no slam try. Python uses the suit shown last, for example
  after 1NT-2NT-3H and an overcall. This was decided: agreeing a suit is clearer.
- With clubs agreed and too few key cards, YAML passes the answer 5C. Python can go on to
  6C, because it looks at the suit shown last instead of the agreed one.
- After 1S-3S Python can bid 4H with 8 hearts. No such hand opens 1S.

After an overcall whole auctions that start with a raise or a cue bid are the same. After a double,
1NT, 2NT or a new suit there is no slam try, because no suit is agreed.

### Not covered

- Responder after a takeout double of the opening.
- Takeout doubles, 1NT overcalls, and the answers to any overcall.
- Every other response to a suit opening: responder passes.
- Openings in other seats, and vulnerability: the 1st seat rules are always used. A few hands
  that should open 2NT open one of a suit.
- In `general.yaml`: game with fewer points when the side is forced to game. Nothing in the
  pilot forces to game.
- Every other opening, overcalls and general competitive bidding.

## Duplication

Decided: shared tables, built for Blackwood and general bidding. The rest is a plan.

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
| 3. Tables inside tables: `Include: slam try` | The bids that start a convention | Built |
| 4. A general table: `Answers: general`. Not every auction may continue with it, so each bid has to say so | General bidding, interference | Built |
| 5. More words about the auction: `partner's suit`, `cheapest raise`, `seat 3`, `not vulnerable` | Answers after an overcall, openings | Built for responder after an overcall. Not the seat or vulnerability |
| 6. Named conditions, such as `invite` | One table for several point ranges | Built |
| 7. A suit variable, `1NT-2C-2M` | Majors | Only if the mirrors still bother |

The cost of shared tables is that an auction can not be read in one place. A command that
prints all the rules for a given auction would make up for that.

### What the shared tables showed

- After the six raises of the pilot, 38 records did the work of 1,241 flat ones, with silent
  opponents: 17 general, 19 for Blackwood, and the 4H and 4S bids over 1H-3H and 1S-3S.
- `Id` can stay parent + bid: a table's name takes the place of the parent, as in
  `blackwood-5C`.
- The suit is worked out when the files are loaded, by following every path from an opening.
  Using `trumps` where no suit is agreed is therefore an error at load time.
- The general table leads back to itself, so it also covers long auctions.
- It also works over interference without a record for any contested auction. What the
  opponents did is in the conditions (`opponents stopped`), not in the `Parent`.
- Bids relative to the auction stay readable: 26 records for responder after an overcall, against
  314 written out by auction. The words are few because the table is built once for each overcall
  when the files are loaded (0.07 seconds for everything), so the engine only sees normal bids.
- The cost is that raises of a major and of a minor are separate records, as partner answers
  them differently. The negative doubles depend on both suits and are no shorter than in Python.
- One table with `trumps` replaced the mirrored records after 1H-3H and 1S-3S.

## Other open questions

- **Responder with 13+ points, no fit and no new suit of 4 cards** passes after an overcall, also
  with their suit stopped: the table has no 3NT bid there. With 5 hearts and 11
  or 12 points after 1C-(1S) there may be no bid either.
- **Missing conditions:** seat, vulnerability, passed hand (only `Forcing` knows it).
- **1S over a 1H overcall** is not forcing, as in C#. Decide whether it should be.
- **Slams after a 1NT opening.** The Python rules try Gerber before the natural 4NT and
  6NT replies, and so does the table. In 3,000 deals with 16+ points opposite a 1NT opening,
  those two were never bid. Decide what is wanted.

## Next steps

1. Use the suit overcalls of the pilot, `overcalls.yaml`, in the normal system, with Python for the
   answers, and delete `suit_overcall`.
2. Convert the first responses to a suit opening (`responses.py`), then the openings and the 2C
   replies. The openings need words for the seat, vulnerability and a passed hand.
3. Then remove the pilot. `general.yaml` and `slam.yaml` do what `compete.py` and `slam.py` do in
   half the lines, so those stay in Python. So may transfers, takeout doubles and `rebids.py`.
4. Write a second system. A candidate is the No Fear Bridge "American style" cheat sheet
   (`bridge_american.md`, not in the repository). Its text conversion lost suit symbols and
   separated point ranges from their bids, so it has to be translated by hand and reviewed.

For each step, compare with the Python rules as the pilot test does. Some Python rules never
fire in the reference deals (`unverified_rules.txt`), so check those by reading.

### How to check a step

- Before Python rules are deleted, compare the old and new code on forced auctions, and keep some
  results as `test_tables.py` does.
- Compare the choices without a hand as well, for every auction that leads to the table. This finds
  what random hands miss, such as rare jumps and what is forcing.
- `tests/unit/test_yaml_pilot.py` has tests to copy from. They compare the calls, the notes and what each
  call shows with the Python rules. `_bid_against` forces the first calls of all four seats,
  to reach auctions that are rare in natural deals.
- Mix random with very strong or long-suited hands, or the slam and jump records never fire.
- Break each new record in turn (`Condition: hearts 13`) and see that some deal then bids
  differently. Compare with the unbroken YAML and not with Python: one known difference would
  make every record look tested.
- For each difference from Python decide which is right. Known ones are listed under
  [Checked against the Python rules](#checked-against-the-python-rules).
